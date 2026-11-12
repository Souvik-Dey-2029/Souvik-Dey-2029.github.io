import logging
from datetime import datetime
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.security.auth import get_current_user, AuthenticatedUser
from app.models.entities import Project, Analysis, Contract, Finding, AnalysisJob, TestExecution
from app.schemas.finding import FindingResponse
from app.schemas.ai import (
    AuditReportContext,
    ReportExecutiveSummaryResponse,
)
from app.services.gemini_service import (
    gemini_service,
    GeminiConfigError,
    GeminiQuotaError,
    GeminiTimeoutError,
    GeminiServiceError,
    GeminiInvalidResponseError,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/reports", tags=["Reports"])


class ReportSummary(BaseModel):
    analysis_id: str
    project_name: str
    contract_name: str
    compiler_version: str
    status: str
    summary: Optional[str] = None
    completed_at: Optional[datetime] = None
    total_findings: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    informational_count: int
    findings: List[FindingResponse]
    ai_executive_summary: Optional[ReportExecutiveSummaryResponse] = None


async def _build_audit_report_context(
    analysis: Analysis,
    project: Project,
    contract: Contract,
    findings: List[Finding],
    db: AsyncSession
) -> AuditReportContext:
    """
    Assembles real Slither static findings and verified EVM replay results into an AuditReportContext.
    """
    crit = sum(1 for f in findings if f.severity == "critical")
    high = sum(1 for f in findings if f.severity == "high")
    med = sum(1 for f in findings if f.severity == "medium")
    low = sum(1 for f in findings if f.severity == "low")
    info = sum(1 for f in findings if f.severity == "informational")

    findings_summary = [
        {
            "id": f.id,
            "title": f.title,
            "vulnerability_type": f.vulnerability_type,
            "severity": f.severity,
            "file": f.file_path,
            "line": f.line_number,
            "detector_id": f.detector_id or "Slither",
            "description": f.description,
        }
        for f in findings
    ]

    # Fetch empirical test replay outcomes if available
    test_query = select(TestExecution).where(TestExecution.analysis_id == analysis.id)
    test_res = await db.execute(test_query)
    test_executions = test_res.scalars().all()

    replay_outcomes = [
        {
            "execution_id": t.id,
            "finding_id": t.finding_id,
            "status": t.status,
            "result_state": t.result_state,
            "framework": t.test_framework,
        }
        for t in test_executions
    ]

    return AuditReportContext(
        project_name=project.name,
        contract_name=contract.name,
        compiler_version=contract.compiler_version,
        status=analysis.status,
        total_findings=len(findings),
        critical_count=crit,
        high_count=high,
        medium_count=med,
        low_count=low,
        informational_count=info,
        findings_summary=findings_summary,
        replay_outcomes=replay_outcomes,
    )


@router.get("/{analysis_id}", response_model=ReportSummary)
async def get_analysis_report(
    analysis_id: str,
    include_ai_summary: bool = Query(default=False, description="Optionally generate an AI executive summary with Gemini"),
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Generates a structured security audit report for a completed analysis.
    If include_ai_summary is requested, generates an optional Gemini AI executive summary.
    If Gemini fails or is unavailable, gracefully returns the normal report without the AI summary.
    """
    query = (
        select(Analysis, Project, Contract)
        .join(Project, Project.id == Analysis.project_id)
        .join(Contract, Contract.id == Analysis.contract_id)
        .where(
            Analysis.id == analysis_id,
            Project.user_id == current_user.user_id
        )
    )
    result = await db.execute(query)
    row = result.first()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis report not found or access denied."
        )

    analysis, project, contract = row[0], row[1], row[2]

    # Fetch all findings
    f_query = select(Finding).where(Finding.analysis_id == analysis_id).order_by(Finding.severity.desc())
    f_res = await db.execute(f_query)
    findings = f_res.scalars().all()

    crit = sum(1 for f in findings if f.severity == "critical")
    high = sum(1 for f in findings if f.severity == "high")
    med = sum(1 for f in findings if f.severity == "medium")
    low = sum(1 for f in findings if f.severity == "low")
    info = sum(1 for f in findings if f.severity == "informational")

    # Optional AI-generated executive summary
    ai_summary: Optional[ReportExecutiveSummaryResponse] = None
    if include_ai_summary:
        try:
            audit_ctx = await _build_audit_report_context(analysis, project, contract, findings, db)
            ai_summary = await gemini_service.generate_audit_executive_summary(audit_ctx)
        except Exception as exc:
            # Fall back gracefully; never block or crash report generation if AI fails
            logger.warning("Optional AI executive summary generation skipped: %s", exc)
            ai_summary = None

    return ReportSummary(
        analysis_id=analysis.id,
        project_name=project.name,
        contract_name=contract.name,
        compiler_version=contract.compiler_version,
        status=analysis.status,
        summary=analysis.summary,
        completed_at=analysis.completed_at,
        total_findings=len(findings),
        critical_count=crit,
        high_count=high,
        medium_count=med,
        low_count=low,
        informational_count=info,
        findings=[
            FindingResponse(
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
            for f in findings
        ],
        ai_executive_summary=ai_summary
    )


@router.post("/{analysis_id}/ai-summary", response_model=ReportExecutiveSummaryResponse)
async def generate_report_ai_summary(
    analysis_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Dedicated action endpoint: Generates an AI executive summary for an audit report.
    Grounded strictly in actual Slither static findings and verified EVM replay outcomes.
    """
    query = (
        select(Analysis, Project, Contract)
        .join(Project, Project.id == Analysis.project_id)
        .join(Contract, Contract.id == Analysis.contract_id)
        .where(
            Analysis.id == analysis_id,
            Project.user_id == current_user.user_id
        )
    )
    result = await db.execute(query)
    row = result.first()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis report not found or access denied."
        )

    analysis, project, contract = row[0], row[1], row[2]

    f_query = select(Finding).where(Finding.analysis_id == analysis_id).order_by(Finding.severity.desc())
    f_res = await db.execute(f_query)
    findings = f_res.scalars().all()

    audit_ctx = await _build_audit_report_context(analysis, project, contract, findings, db)
    try:
        summary_response = await gemini_service.generate_audit_executive_summary(audit_ctx)
        return summary_response
    except GeminiConfigError as ce:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(ce))
    except GeminiQuotaError as qe:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(qe))
    except GeminiTimeoutError as te:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail=str(te))
    except (GeminiInvalidResponseError, GeminiServiceError) as se:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(se))


@router.get("/{analysis_id}/markdown")
async def download_markdown_report(
    analysis_id: str,
    include_ai_summary: bool = Query(default=False, description="Include AI executive summary in markdown"),
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Returns a downloadable, audit-grade Markdown report for offline archival.
    Optionally embeds the AI-generated executive summary when requested.
    """
    report_data = await get_analysis_report(
        analysis_id=analysis_id,
        include_ai_summary=include_ai_summary,
        db=db,
        current_user=current_user
    )
    
    md_lines = [
        f"# ExploitReplay Security Audit Report",
        f"",
        f"- **Project:** {report_data.project_name}",
        f"- **Contract:** {report_data.contract_name} (solc {report_data.compiler_version})",
        f"- **Analysis ID:** {report_data.analysis_id}",
        f"- **Status:** {report_data.status.upper()}",
        f"- **Summary:** {report_data.summary or 'N/A'}",
        f"- **Completed At:** {report_data.completed_at.isoformat() if report_data.completed_at else 'In Progress'}",
        f"",
        f"## Quantitative Findings Summary",
        f"",
        f"- Total Findings: {report_data.total_findings}",
        f"- Critical: {report_data.critical_count}",
        f"- High: {report_data.high_count}",
        f"- Medium: {report_data.medium_count}",
        f"- Low: {report_data.low_count}",
        f"- Informational: {report_data.informational_count}",
        f"",
    ]

    # Embed AI Executive Summary if available
    if report_data.ai_executive_summary:
        ai_s = report_data.ai_executive_summary
        md_lines.extend([
            f"## AI Executive Summary (Optional Assistant)",
            f"",
            f"> [!NOTE]",
            f"> {ai_s.disclaimer}",
            f"",
            f"### Overview",
            f"{ai_s.audit_overview}",
            f"",
            f"### Key Detected Vulnerabilities",
        ])
        for v in ai_s.important_vulnerabilities:
            md_lines.append(f"- {v}")
        md_lines.extend([
            f"",
            f"### Major Security Risks",
        ])
        for r in ai_s.major_security_risks:
            md_lines.append(f"- {r}")
        md_lines.extend([
            f"",
            f"### Exploit Replay Outcomes",
            f"{ai_s.exploit_replay_outcomes}",
            f"",
            f"### Recommended Next Steps",
        ])
        for s in ai_s.recommended_next_steps:
            md_lines.append(f"- {s}")
        md_lines.extend([f"", f"---", f""])

    md_lines.extend([
        f"## Vulnerability Findings",
        f""
    ])

    if not report_data.findings:
        md_lines.extend([
            f"> [!NOTE]",
            f"> No supported vulnerabilities detected by the current analysis.",
            f"> This does not prove the contract is secure or free of vulnerabilities outside the supported rule set.",
            f""
        ])

    for idx, f in enumerate(report_data.findings, start=1):
        md_lines.extend([
            f"### {idx}. [{f.severity.upper()}] {f.title}",
            f"",
            f"- **Type:** {f.vulnerability_type}",
            f"- **Location:** {f.file_path}:{f.line_number or 'Global'}",
            f"- **Verification:** {f.verification_status}",
            f"- **Historical Reference:** {f.historical_reference or 'None'}",
            f"",
            f"**Description:**",
            f"{f.description}",
            f"",
            f"**Attack Preconditions:**",
            f"{f.attack_preconditions or 'None specified'}",
            f"",
            f"**Remediation Guidance:**",
            f"{f.remediation_guidance or 'Standard defensive patterns apply'}",
            f"",
            f"---",
            f""
        ])

    from fastapi.responses import PlainTextResponse
    return PlainTextResponse(
        content="\n".join(md_lines),
        media_type="text/markdown",
        headers={"Content-Disposition": f"attachment; filename=ExploitReplay_Audit_{report_data.contract_name}.md"}
    )
