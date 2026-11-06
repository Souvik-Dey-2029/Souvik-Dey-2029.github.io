from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.security.auth import get_current_user, AuthenticatedUser
from app.models.entities import Project, Analysis, Finding, Contract, TestExecution, PatchVerification
from app.schemas.replay import (
    ReplayExecuteRequest,
    ReplayResponse,
    PatchVerificationRequest,
    PatchVerificationResponse
)
from app.services.foundry_runner import foundry_runner

router = APIRouter(prefix="/replays", tags=["Sandbox Replays"])

def get_utc_now() -> datetime:
    return datetime.now(timezone.utc)

@router.post("/execute", response_model=ReplayResponse, status_code=status.HTTP_201_CREATED)
async def execute_replay(
    req: ReplayExecuteRequest,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Executes a controlled Foundry sandbox test against a specific vulnerability finding.
    Returns explicit result states: REPRODUCED | NOT_REPRODUCED | INCONCLUSIVE.
    """
    # 1. Fetch Finding and Contract source
    query = (
        select(Finding, Contract.source_code, Contract.file_name)
        .join(Analysis, Analysis.id == Finding.analysis_id)
        .join(Project, Project.id == Analysis.project_id)
        .join(Contract, Contract.id == Analysis.contract_id)
        .where(
            Finding.id == req.finding_id,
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

    finding, source_code, contract_name = row[0], row[1], row[2]
    clean_contract_name = (contract_name or "TargetContract").replace(".sol", "")

    # 2. Run isolated EVM execution
    run_res = await foundry_runner.execute_exploit_replay(
        contract_source=source_code or "",
        vulnerability_type=finding.vulnerability_type,
        contract_name=clean_contract_name,
        custom_harness=req.custom_harness
    )

    # 3. Record TestExecution in database
    execution = TestExecution(
        analysis_id=finding.analysis_id,
        finding_id=finding.id,
        user_id=current_user.user_id,
        incident_id=req.incident_id,
        test_framework="foundry",
        status=run_res["status"],
        result_state=run_res["result_state"],
        execution_trace=run_res["execution_trace"],
        gas_used=run_res["gas_used"],
        duration_ms=run_res["duration_ms"],
        stdout=run_res["stdout"],
        stderr=run_res["stderr"],
        error_message=run_res["error_message"],
        executed_at=get_utc_now()
    )
    db.add(execution)

    # 4. Update finding verification_status based on empirical replay
    if run_res["result_state"] == "REPRODUCED":
        finding.verification_status = "verified"
    elif run_res["result_state"] == "NOT_REPRODUCED":
        finding.verification_status = "disproved"

    await db.commit()
    await db.refresh(execution)

    return ReplayResponse(
        id=execution.id,
        finding_id=execution.finding_id,
        incident_id=execution.incident_id,
        test_framework=execution.test_framework,
        status=execution.status,
        result_state=execution.result_state,
        execution_trace=execution.execution_trace,
        gas_used=execution.gas_used,
        duration_ms=execution.duration_ms,
        stdout=execution.stdout,
        stderr=execution.stderr,
        error_message=execution.error_message,
        executed_at=execution.executed_at,
        created_at=execution.created_at
    )

@router.get("/{execution_id}", response_model=ReplayResponse)
async def get_replay_result(
    execution_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Retrieves execution trace, gas usage, and result state for a sandbox test execution.
    """
    query = (
        select(TestExecution)
        .join(Finding, Finding.id == TestExecution.finding_id)
        .join(Analysis, Analysis.id == Finding.analysis_id)
        .join(Project, Project.id == Analysis.project_id)
        .where(
            TestExecution.id == execution_id,
            Project.user_id == current_user.user_id
        )
    )
    result = await db.execute(query)
    execution = result.scalar_one_or_none()
    if not execution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test execution not found or access denied."
        )

    return ReplayResponse(
        id=execution.id,
        finding_id=execution.finding_id,
        incident_id=execution.incident_id,
        test_framework=execution.test_framework,
        status=execution.status,
        result_state=execution.result_state,
        execution_trace=execution.execution_trace,
        gas_used=execution.gas_used,
        duration_ms=execution.duration_ms,
        stdout=execution.stdout,
        stderr=execution.stderr,
        error_message=execution.error_message,
        executed_at=execution.executed_at,
        created_at=execution.created_at
    )

@router.post("/patch-verify", response_model=PatchVerificationResponse)
async def verify_patch(
    req: PatchVerificationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Executes a comparative regression test: runs the exploit harness against
    both vulnerable and patched implementations to confirm that the vulnerability is neutralized
    while legitimate contract operations remain intact.
    """
    # 1. Fetch Finding and Vulnerable Contract
    query = (
        select(Finding, Contract)
        .join(Analysis, Analysis.id == Finding.analysis_id)
        .join(Project, Project.id == Analysis.project_id)
        .join(Contract, Contract.id == Analysis.contract_id)
        .where(
            Finding.id == req.finding_id,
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

    finding, vuln_contract = row[0], row[1]
    clean_name = vuln_contract.name.replace(".sol", "")

    # 2. Execute comparative patch verification
    verification_res = await foundry_runner.execute_patch_verification(
        vulnerable_source=vuln_contract.source_code or "",
        patched_source=req.patched_source_code,
        vulnerability_type=finding.vulnerability_type,
        contract_name=clean_name
    )

    # 3. Create records
    patch_run = verification_res["patched_run"]
    execution = TestExecution(
        analysis_id=finding.analysis_id,
        finding_id=finding.id,
        user_id=current_user.user_id,
        incident_id=req.incident_id,
        test_framework="foundry",
        status=patch_run.get("status", "completed"),
        result_state=patch_run.get("result_state", "NOT_REPRODUCED"),
        execution_trace=patch_run.get("execution_trace", patch_run.get("stdout", "")),
        gas_used=patch_run.get("gas_used"),
        duration_ms=patch_run.get("duration_ms", 0),
        stdout=patch_run.get("stdout", ""),
        stderr=patch_run.get("stderr", ""),
        error_message=patch_run.get("error_message"),
        executed_at=get_utc_now()
    )
    db.add(execution)
    await db.flush()

    patch_rec = PatchVerification(
        test_execution_id=execution.id,
        finding_id=finding.id,
        user_id=current_user.user_id,
        vulnerable_contract_id=vuln_contract.id,
        patched_contract_id=None,
        exploit_blocked=verification_res["exploit_blocked"],
        legitimate_flow_preserved=verification_res["legitimate_flow_preserved"],
        verification_verdict=verification_res["verdict"],
        summary=verification_res["summary"]
    )
    db.add(patch_rec)
    await db.commit()
    await db.refresh(patch_rec)

    replay_resp = ReplayResponse(
        id=execution.id,
        finding_id=execution.finding_id,
        incident_id=execution.incident_id,
        test_framework=execution.test_framework,
        status=execution.status,
        result_state=execution.result_state,
        execution_trace=execution.execution_trace,
        gas_used=execution.gas_used,
        duration_ms=execution.duration_ms,
        stdout=execution.stdout,
        stderr=execution.stderr,
        error_message=execution.error_message,
        executed_at=execution.executed_at,
        created_at=execution.created_at
    )

    return PatchVerificationResponse(
        id=patch_rec.id,
        test_execution_id=execution.id,
        vulnerable_contract_id=vuln_contract.id,
        patched_contract_id=patch_rec.patched_contract_id,
        exploit_blocked=patch_rec.exploit_blocked,
        legitimate_flow_preserved=patch_rec.legitimate_flow_preserved,
        verification_verdict=patch_rec.verification_verdict,
        failure_kind=verification_res.get("failure_kind"),
        summary=patch_rec.summary,
        test_execution=replay_resp,
        created_at=patch_rec.created_at
    )

