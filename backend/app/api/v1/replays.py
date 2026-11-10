import re
import json
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any, Tuple
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.security.auth import get_current_user, AuthenticatedUser
from app.models.entities import Project, Analysis, Finding, Contract, TestExecution, PatchVerification
from app.schemas.replay import (
    ReplayExecuteRequest,
    ReplayCreateRequest,
    ReplayResponse,
    ReplayStatusResponse,
    ReplayTraceResponse,
    ReplayReportResponse,
    ReplayDetailsResponse,
    ReplayListItemResponse,
    ReplayCancelResponse,
    PatchVerificationRequest,
    PatchVerificationResponse
)
from app.services.foundry_runner import foundry_runner
from app.services.replay_service import replay_service
from app.services.transaction_trace_service import transaction_trace_service
from app.services.replay_report_service import replay_report_service

router = APIRouter(prefix="/replays", tags=["Sandbox Replays"])

def get_utc_now() -> datetime:
    return datetime.now(timezone.utc)

def extract_metadata_and_clean_trace(raw_trace: str) -> Tuple[Dict[str, Any], str]:
    if not raw_trace:
        return {}, ""
    if raw_trace.startswith("/* METADATA:"):
        end_idx = raw_trace.find("*/\n")
        if end_idx != -1:
            try:
                meta_json = raw_trace[len("/* METADATA:"):end_idx].strip()
                dep_info = json.loads(meta_json)
                clean_trace = raw_trace[end_idx + 3:]
                return dep_info, clean_trace
            except Exception:
                pass
    return {}, raw_trace


@router.get("", response_model=List[ReplayListItemResponse])
async def list_replays(
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Returns all dynamic EVM replays executed by the authenticated user, ordered by creation date descending.
    """
    query = (
        select(TestExecution, Finding, Contract, Project.id)
        .join(Finding, Finding.id == TestExecution.finding_id, isouter=True)
        .join(Analysis, Analysis.id == Finding.analysis_id, isouter=True)
        .join(Project, Project.id == Analysis.project_id, isouter=True)
        .join(Contract, Contract.id == Analysis.contract_id, isouter=True)
        .where(TestExecution.user_id == current_user.user_id)
        .order_by(TestExecution.created_at.desc())
    )
    res = await db.execute(query)
    rows = res.all()

    items = []
    for row in rows:
        execution = row[0]
        finding = row[1]
        contract = row[2]
        proj_id = row[3]

        job = replay_service.get_job_state(execution.id)
        if job:
            status_val = job.get("status", execution.status)
            stage_val = job.get("stage", "completed")
            progress_val = job.get("progress_percent", 100)
            res_state = job.get("result_state", execution.result_state)
            badge = job.get("verdict_badge")
            c_name = job.get("contract_name") or (contract.file_name if contract else "TargetContract").replace(".sol", "")
        else:
            status_val = execution.status
            stage_val = "completed" if execution.execution_status in ("REPRODUCED", "NOT_REPRODUCED", "INCONCLUSIVE", "TEST_EXECUTION_FAILED", "FAILED") else "running"
            progress_val = 100 if stage_val == "completed" else 50
            res_state = execution.result_state
            badge = (
                "CONFIRMED_VULNERABLE" if res_state == "REPRODUCED"
                else ("NOT_REPRODUCIBLE" if res_state == "NOT_REPRODUCED" else "INCONCLUSIVE")
            )
            c_name = (contract.file_name if contract else "TargetContract").replace(".sol", "")

        items.append(
            ReplayListItemResponse(
                id=execution.id,
                finding_id=execution.finding_id if finding else None,
                finding_title=finding.title if finding else None,
                vulnerability_type=finding.vulnerability_type if finding else None,
                severity=finding.severity if finding else None,
                project_id=proj_id,
                contract_name=c_name,
                status=status_val,
                stage=stage_val,
                progress_percent=progress_val,
                result_state=res_state,
                verdict_badge=badge,
                gas_used=execution.gas_used,
                duration_ms=execution.duration_ms,
                created_at=execution.created_at,
                executed_at=execution.completed_at or execution.started_at,
            )
        )

    return items


@router.post("", response_model=ReplayStatusResponse, status_code=status.HTTP_201_CREATED)
async def create_replay(
    req: ReplayCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Initiates an asynchronous isolated Dynamic EVM Replay job.
    Compiles with Forge, boots local Anvil node, deploys contract, executes security tests,
    and returns initial execution state for live stepper polling.
    """
    try:
        execution = await replay_service.initiate_replay(
            user_id=current_user.user_id,
            finding_id=req.finding_id,
            contract_id=req.contract_id,
            project_id=req.project_id,
            incident_id=req.incident_id,
            custom_harness=req.custom_harness,
            compiler_version=req.compiler_version or "0.8.20",
        )
        return ReplayStatusResponse(
            id=execution.id,
            status="queued",
            stage="initializing",
            progress_percent=10,
            result_state="INCONCLUSIVE",
            started_at=execution.started_at or get_utc_now(),
        )
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to initiate replay: {e}"
        )


@router.get("/{execution_id}/status", response_model=ReplayStatusResponse)
async def get_replay_status(
    execution_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Polling status endpoint returning real-time progress and stage of a replay job.
    """
    # 1. Check in-memory active job tracker first
    job = replay_service.get_job_state(execution_id)
    if job and job.get("user_id") == current_user.user_id:
        return ReplayStatusResponse(
            id=execution_id,
            status=job.get("status", "running"),
            stage=job.get("stage", "executing_test"),
            progress_percent=job.get("progress_percent", 50),
            result_state=job.get("result_state"),
            error_message=job.get("error_message"),
            started_at=job.get("started_at"),
            completed_at=job.get("completed_at"),
        )

    # 2. Check Database record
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

    is_done = execution.execution_status in ("REPRODUCED", "NOT_REPRODUCED", "INCONCLUSIVE", "TEST_EXECUTION_FAILED", "FAILED")
    status_str = "completed" if execution.execution_status in ("REPRODUCED", "NOT_REPRODUCED", "INCONCLUSIVE") else ("failed" if execution.execution_status == "FAILED" else execution.status)
    return ReplayStatusResponse(
        id=execution.id,
        status=status_str,
        stage="completed" if is_done else "running",
        progress_percent=100 if is_done else 50,
        result_state=execution.result_state,
        error_message=execution.error_message,
        started_at=execution.started_at,
        completed_at=execution.completed_at,
    )


@router.get("/{execution_id}/traces", response_model=ReplayTraceResponse)
async def get_replay_traces(
    execution_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Returns hierarchical call traces and execution output for a replay run.
    """
    job = replay_service.get_job_state(execution_id)
    if job and job.get("user_id") == current_user.user_id:
        return ReplayTraceResponse(
            id=execution_id,
            execution_trace=job.get("stdout") or job.get("traces"),
            structured_traces=job.get("structured_traces", []),
            raw_stdout=job.get("stdout"),
            raw_stderr=job.get("stderr"),
        )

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

    dep_info, clean_trace = extract_metadata_and_clean_trace(execution.execution_trace or "")
    steps = transaction_trace_service.parse_forge_traces(clean_trace)
    traces_dict = [s.to_dict() for s in steps]

    return ReplayTraceResponse(
        id=execution.id,
        execution_trace=clean_trace,
        structured_traces=traces_dict,
        raw_stdout=clean_trace,
        raw_stderr=execution.stderr,
    )


@router.get("/{execution_id}/report", response_model=ReplayReportResponse)
async def get_replay_report(
    execution_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Generates and returns the full structured and markdown security replay report.
    """
    job = replay_service.get_job_state(execution_id)
    if job and job.get("user_id") == current_user.user_id and job.get("report"):
        rep = job["report"]
        return ReplayReportResponse(
            id=execution_id,
            project_id=job.get("project_id"),
            contract_name=rep.get("contract_name"),
            result_state=rep.get("result_state", "INCONCLUSIVE"),
            verdict_badge=rep.get("verdict_badge", "INCONCLUSIVE"),
            duration_ms=rep.get("duration_ms"),
            report=rep,
            markdown_report=rep.get("markdown_report", ""),
        )

    query = (
        select(TestExecution, Finding, Contract, Project.id)
        .join(Finding, Finding.id == TestExecution.finding_id)
        .join(Analysis, Analysis.id == Finding.analysis_id)
        .join(Project, Project.id == Analysis.project_id)
        .join(Contract, Contract.id == Analysis.contract_id, isouter=True)
        .where(
            TestExecution.id == execution_id,
            Project.user_id == current_user.user_id
        )
    )
    result = await db.execute(query)
    row = result.first()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test execution not found or access denied."
        )

    execution, finding, contract, proj_id = row[0], row[1], row[2], row[3]
    contract_name = (
        foundry_runner._find_primary_contract_name(contract.source_code, contract.file_name)
        if contract and contract.source_code
        else (contract.file_name.replace(".sol", "") if contract and contract.file_name else "TargetContract")
    )

    dep_info, clean_trace = extract_metadata_and_clean_trace(execution.execution_trace or "")

    affected_fn = finding.affected_function if finding else None
    if finding and (not affected_fn or affected_fn == "None"):
        title = finding.title or ""
        desc = getattr(finding, "description", "") or ""
        m = re.search(r"'([A-Za-z0-9_]+)'", title) or re.search(r'\b[A-Za-z0-9_]+\.([A-Za-z0-9_]+)\(', desc)
        if m:
            affected_fn = m.group(1)
        elif contract and "withdraw" in (contract.source_code or "").lower():
            affected_fn = "withdraw"
        else:
            affected_fn = "withdraw"

    finding_dict = {
        "id": finding.id,
        "title": finding.title,
        "vulnerability_type": finding.vulnerability_type,
        "severity": finding.severity,
        "detector_id": finding.detector_id,
        "affected_function": affected_fn,
        "line_start": finding.line_start,
        "line_end": finding.line_end,
    }

    steps = transaction_trace_service.parse_forge_traces(clean_trace)
    traces_dict = [s.to_dict() for s in steps]

    tx_metrics = transaction_trace_service.compute_trace_metrics(
        traces=steps,
        deployment_details=dep_info,
        result_state=execution.result_state,
        raw_stdout=clean_trace,
        total_gas=execution.gas_used,
    )

    generated_report = replay_report_service.generate_report(
        replay_id=execution.id,
        project_id=proj_id or "",
        contract_name=contract_name,
        result_state=execution.result_state,
        execution_environment=execution.execution_environment,
        duration_ms=execution.duration_ms or 0,
        finding_details=finding_dict,
        deployment_details=dep_info,
        transaction_metrics=tx_metrics,
        traces=traces_dict,
        raw_stdout=clean_trace,
        raw_stderr=execution.stderr,
        error_message=execution.error_message,
    )

    return ReplayReportResponse(
        id=execution.id,
        project_id=proj_id,
        contract_name=contract_name,
        result_state=execution.result_state,
        verdict_badge=generated_report["verdict_badge"],
        duration_ms=execution.duration_ms,
        report=generated_report,
        markdown_report=generated_report["markdown_report"],
    )


@router.post("/{execution_id}/cancel", response_model=ReplayCancelResponse)
async def cancel_replay(
    execution_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Cancels an active or queued dynamic EVM replay job.
    """
    job = replay_service.get_job_state(execution_id)
    if not job or job.get("user_id") != current_user.user_id:
        # Check DB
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
        res = await db.execute(query)
        execution = res.scalar_one_or_none()
        if not execution:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Replay not found.")

        if execution.status in ("completed", "failed"):
            return ReplayCancelResponse(
                id=execution_id,
                cancelled=False,
                message=f"Replay already finished with status '{execution.status}'."
            )

        execution.status = "failed"
        execution.error_message = "Replay cancelled by user."
        await db.commit()
        return ReplayCancelResponse(
            id=execution_id,
            cancelled=True,
            message="Replay marked as cancelled."
        )

    cancelled = replay_service.cancel_job(execution_id)
    return ReplayCancelResponse(
        id=execution_id,
        cancelled=cancelled,
        message="Replay execution cancelled." if cancelled else "Could not cancel replay."
    )


@router.post("/execute", response_model=ReplayResponse, status_code=status.HTTP_201_CREATED)
async def execute_replay(
    req: ReplayExecuteRequest,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Executes a controlled Foundry sandbox test against a specific vulnerability finding.
    Returns explicit result states: REPRODUCED | NOT_REPRODUCED | TEST_EXECUTION_FAILED | INCONCLUSIVE.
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


@router.get("/{execution_id}", response_model=ReplayDetailsResponse)
async def get_replay_result(
    execution_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Retrieves full execution details, traces, gas usage, and result state for a sandbox test execution.
    """
    # Check in-memory first for rich live data
    job = replay_service.get_job_state(execution_id)
    if job and job.get("user_id") == current_user.user_id:
        return ReplayDetailsResponse(
            id=execution_id,
            finding_id=job.get("finding_id"),
            incident_id=job.get("incident_id"),
            project_id=job.get("project_id"),
            contract_id=job.get("contract_id"),
            contract_name=job.get("contract_name"),
            test_framework="foundry",
            status=job.get("status", "running"),
            stage=job.get("stage", "completed"),
            progress_percent=job.get("progress_percent", 100),
            result_state=job.get("result_state", "INCONCLUSIVE"),
            verdict_badge=job.get("verdict_badge"),
            deployed_contract_address=job.get("deployed_contract_address"),
            deployment_transaction_hash=job.get("deployment_transaction_hash"),
            gas_used=job.get("gas_used"),
            duration_ms=job.get("duration_ms"),
            execution_trace=job.get("stdout") or job.get("execution_trace"),
            structured_traces=job.get("structured_traces", []),
            stdout=job.get("stdout"),
            stderr=job.get("stderr"),
            error_message=job.get("error_message"),
            report=job.get("report"),
            markdown_report=job.get("markdown_report"),
            executed_at=job.get("completed_at"),
            created_at=job.get("started_at") or get_utc_now(),
        )

    query = (
        select(TestExecution, Finding, Contract, Project.id)
        .join(Finding, Finding.id == TestExecution.finding_id)
        .join(Analysis, Analysis.id == Finding.analysis_id)
        .join(Project, Project.id == Analysis.project_id)
        .join(Contract, Contract.id == Analysis.contract_id, isouter=True)
        .where(
            TestExecution.id == execution_id,
            Project.user_id == current_user.user_id
        )
    )
    result = await db.execute(query)
    row = result.first()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test execution not found or access denied."
        )

    execution, finding, contract, proj_id = row[0], row[1], row[2], row[3]
    contract_name = (
        foundry_runner._find_primary_contract_name(contract.source_code, contract.file_name)
        if contract and contract.source_code
        else (contract.file_name.replace(".sol", "") if contract and contract.file_name else "TargetContract")
    )

    dep_info, clean_trace = extract_metadata_and_clean_trace(execution.execution_trace or "")
    steps = transaction_trace_service.parse_forge_traces(clean_trace)
    traces_dict = [s.to_dict() for s in steps]

    finding_dict = None
    if finding:
        affected_fn = finding.affected_function
        if not affected_fn or affected_fn == "None":
            title = finding.title or ""
            desc = getattr(finding, "description", "") or ""
            m = re.search(r"'([A-Za-z0-9_]+)'", title) or re.search(r'\b[A-Za-z0-9_]+\.([A-Za-z0-9_]+)\(', desc)
            if m:
                affected_fn = m.group(1)
            elif contract and "withdraw" in (contract.source_code or "").lower():
                affected_fn = "withdraw"
            else:
                affected_fn = "withdraw"

        finding_dict = {
            "id": finding.id,
            "title": finding.title,
            "vulnerability_type": finding.vulnerability_type,
            "severity": finding.severity,
            "detector_id": finding.detector_id,
            "affected_function": affected_fn,
            "line_start": finding.line_start,
            "line_end": finding.line_end,
        }

    tx_metrics = transaction_trace_service.compute_trace_metrics(
        traces=steps,
        deployment_details=dep_info,
        result_state=execution.result_state,
        raw_stdout=clean_trace,
        total_gas=execution.gas_used,
    )

    generated_report = replay_report_service.generate_report(
        replay_id=execution.id,
        project_id=proj_id or "",
        contract_name=contract_name,
        result_state=execution.result_state,
        execution_environment=execution.execution_environment,
        duration_ms=execution.duration_ms or 0,
        finding_details=finding_dict,
        deployment_details=dep_info,
        transaction_metrics=tx_metrics,
        traces=traces_dict,
        raw_stdout=clean_trace,
        raw_stderr=execution.stderr,
        error_message=execution.error_message,
    )

    is_done = execution.execution_status in ("REPRODUCED", "NOT_REPRODUCED", "INCONCLUSIVE", "TEST_EXECUTION_FAILED", "FAILED")
    status_str = "completed" if execution.execution_status in ("REPRODUCED", "NOT_REPRODUCED", "INCONCLUSIVE") else ("failed" if execution.execution_status in ("TEST_EXECUTION_FAILED", "FAILED") else execution.status)

    return ReplayDetailsResponse(
        id=execution.id,
        finding_id=execution.finding_id,
        incident_id=execution.incident_id,
        project_id=proj_id,
        contract_id=contract.id if contract else None,
        contract_name=contract_name,
        test_framework=execution.test_framework,
        status=status_str,
        stage="completed" if is_done else "running",
        progress_percent=100 if is_done else 50,
        result_state=execution.result_state,
        verdict_badge=generated_report["verdict_badge"],
        deployed_contract_address=dep_info.get("contract_address"),
        deployment_transaction_hash=dep_info.get("transaction_hash"),
        gas_used=execution.gas_used,
        duration_ms=execution.duration_ms,
        execution_trace=clean_trace,
        structured_traces=traces_dict,
        stdout=clean_trace,
        stderr=execution.stderr,
        error_message=execution.error_message,
        report=generated_report,
        markdown_report=generated_report["markdown_report"],
        executed_at=execution.executed_at,
        created_at=execution.created_at,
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
