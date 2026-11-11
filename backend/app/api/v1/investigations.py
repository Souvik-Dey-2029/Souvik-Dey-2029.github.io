import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.security.auth import get_current_user, AuthenticatedUser
from app.models.entities import Project, Analysis, Finding, Contract, TestExecution
from app.schemas.finding import (
    InvestigationResponse,
    FindingResponse,
    AffectedCode,
    HistoricalEvidenceItem,
    PreconditionEvaluationItem,
    TestExecutionInfo,
    RemediationPlan
)
from app.services.retrieval_engine import historical_correlation_engine
from app.services.ai_investigation import ai_investigation_engine
from app.services.exploit_corpus import seed_incident_corpus

router = APIRouter(prefix="/investigations", tags=["Investigations"])
logger = logging.getLogger(__name__)

@router.get("/{finding_id}", response_model=InvestigationResponse)
async def get_investigation(
    finding_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Returns structured, evidence-based investigation data connecting
    code intelligence, verified historical exploit matches, and EVM replay status.
    """
    # Ensure seed incident corpus is available in DB
    await seed_incident_corpus(db)

    query = (
        select(Finding, Contract.source_code)
        .join(Analysis, Analysis.id == Finding.analysis_id)
        .join(Project, Project.id == Analysis.project_id)
        .join(Contract, Contract.id == Analysis.contract_id)
        .where(
            Finding.id == finding_id,
            Project.user_id == current_user.user_id
        )
    )
    result = await db.execute(query)
    row = result.first()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Finding not found or access denied."
        )

    f, source_code = row[0], row[1]

    # Extract affected code window around line_number
    affected_code = None
    code_snippet = ""
    if source_code and f.line_number:
        lines = source_code.splitlines()
        if 1 <= f.line_number <= len(lines):
            start = max(1, f.line_number - 4)
            end = min(len(lines), f.line_number + 5)
            code_snippet = "\n".join(lines[start - 1 : end])
            affected_code = AffectedCode(
                file_path=f.file_path,
                start_line=start,
                end_line=end,
                code_snippet=code_snippet
            )
        else:
            logger.warning(
                "Finding %s source line %s is outside its contract source (%s lines); omitting stale source context",
                finding_id,
                f.line_number,
                len(lines),
            )

    # Check for any prior test executions for this finding
    exec_query = select(TestExecution).where(TestExecution.finding_id == finding_id).order_by(TestExecution.created_at.desc())
    exec_res = await db.execute(exec_query)
    latest_exec = exec_res.scalars().first()

    # Dynamic Historical Incident Correlation
    code_features = {
        "has_external_call": ".call{" in (source_code or "") or ".call.value(" in (source_code or ""),
        "cei_violation": "reentrancy" in f.vulnerability_type.lower() or "cei" in f.title.lower(),
        "has_reentrancy_guard": "nonreentrant" in (source_code or "").lower(),
        "has_selfdestruct": "selfdestruct(" in (source_code or "") or "suicide(" in (source_code or ""),
        "has_unprotected_init": "initwallet" in (source_code or "").lower() or ("initialize(" in (source_code or "").lower() and "onlyowner" not in (source_code or "").lower()),
        "is_unprotected": "unprotected" in f.title.lower() or "uncertain" in f.title.lower()
    }

    retrieval_res = await historical_correlation_engine.retrieve_matches(
        session=db,
        query_text=f"{f.title} {f.vulnerability_type} {f.description}",
        vulnerability_category=f.vulnerability_type,
        code_features=code_features,
        limit=3
    )

    historical_items: List[HistoricalEvidenceItem] = []
    for match in retrieval_res.matches:
        preconditions = [
            PreconditionEvaluationItem(
                description=p.description,
                status=p.status,
                evidence_type=p.evidence_type,
                evidence=p.evidence
            )
            for p in match.precondition_evaluation
        ]

        historical_items.append(
            HistoricalEvidenceItem(
                incident_id=match.incident.incident_id,
                incident_name=f"{match.incident.name} ({match.incident.incident_id})",
                vulnerability_category=match.incident.vulnerability_category,
                match_strength=match.match_strength,
                similarity_score=match.relevance_score,
                root_cause=match.incident.root_cause,
                attack_mechanism=match.attack_mechanism,
                why_it_matches=match.why_it_matches,
                preconditions=preconditions,
                summary=f"[{match.match_strength} MATCH] {match.why_it_matches} Root Cause: {match.incident.root_cause}",
                mitigation=match.incident.mitigation,
                evidence_urls=match.incident.evidence_urls or []
            )
        )

    # Generate investigation synthesis
    ai_analysis = ai_investigation_engine.generate_investigation(
        finding=f,
        code_snippet=code_snippet,
        historical_matches=retrieval_res.matches,
        has_foundry_run=latest_exec is not None,
        execution_result=latest_exec.result_state if latest_exec else None
    )

    # Determine real test execution info
    if latest_exec:
        test_info = TestExecutionInfo(
            test_framework=f"Foundry / EVM Sandbox ({latest_exec.test_framework})",
            test_status=f"{latest_exec.status.upper()} - {latest_exec.result_state}",
            exploit_harness_available=True
        )
    else:
        test_info = TestExecutionInfo(
            test_framework="Foundry / Anvil (Controlled Sandbox)",
            test_status="ready_to_execute",
            exploit_harness_available=True
        )

    remediation = RemediationPlan(
        suggested_diff=ai_analysis["suggested_diff"],
        summary=ai_analysis["remediation_summary"]
    )

    finding_resp = FindingResponse(
        id=f.id,
        analysis_id=f.analysis_id,
        title=f.title,
        vulnerability_type=f.vulnerability_type,
        severity=f.severity,
        description=f.description,
        file_path=f.file_path,
        line_number=f.line_number,
        verification_status=f.verification_status,
        attack_preconditions=f.attack_preconditions,
        remediation_guidance=f.remediation_guidance,
        historical_reference=f.historical_reference,
        created_at=f.created_at
    )

    return InvestigationResponse(
        finding=finding_resp,
        affected_code=affected_code,
        explanation=f"{ai_analysis['explanation']} {ai_analysis['uncertainty_assessment']}",
        historical_evidence=historical_items,
        has_relevant_incident=retrieval_res.has_relevant_matches,
        attack_preconditions=ai_analysis["attack_preconditions"],
        related_patterns=ai_analysis["related_patterns"],
        test_execution=test_info,
        remediation=remediation
    )
