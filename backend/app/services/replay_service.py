"""
Dynamic EVM Replay Orchestration Service
Coordinates contract validation, compilation, ephemeral Anvil node lifecycle,
contract deployment, Forge security test execution, trace capture, and report generation.
"""

import os
import re
import json
import time
import logging
import asyncio
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.models.entities import Project, Contract, Finding, TestExecution
from app.services.foundry_runner import foundry_runner
from app.services.anvil_manager import anvil_manager, AnvilInstance
from app.services.contract_deployment_service import contract_deployment_service, DeploymentResult
from app.services.transaction_trace_service import transaction_trace_service
from app.services.replay_report_service import replay_report_service

logger = logging.getLogger("exploitreplay.replay")


def get_utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ReplayService:
    """
    Coordinates asynchronous execution of dynamic EVM replay jobs.
    """

    def __init__(self):
        self._jobs: Dict[str, Dict[str, Any]] = {}

    def get_job_state(self, replay_id: str) -> Optional[Dict[str, Any]]:
        return self._jobs.get(replay_id)

    def cancel_job(self, replay_id: str) -> bool:
        job = self._jobs.get(replay_id)
        if job and job.get("status") in ("queued", "running"):
            job["cancel_requested"] = True
            job["status"] = "cancelled"
            job["stage"] = "cancelled"
            job["error_message"] = "Replay execution was cancelled by user."
            job["completed_at"] = get_utc_now()
            return True
        return False

    async def initiate_replay(
        self,
        user_id: str,
        finding_id: Optional[str] = None,
        contract_id: Optional[str] = None,
        project_id: Optional[str] = None,
        incident_id: Optional[str] = None,
        custom_harness: Optional[str] = None,
        compiler_version: str = "0.8.20",
    ) -> TestExecution:
        """
        Validates request, persists initial TestExecution row, and spawns the background workflow.
        """
        async with AsyncSessionLocal() as db:
            # 1. Resolve finding, contract, and project
            finding = None
            contract = None
            resolved_project_id = project_id
            analysis_id = None

            if finding_id:
                f_query = (
                    select(Finding, Contract, Project.id)
                    .join(Contract, Contract.id == Finding.contract_id, isouter=True)
                    .join(Project, Project.user_id == user_id, isouter=True)
                    .where(Finding.id == finding_id)
                )
                f_res = await db.execute(f_query)
                row = f_res.first()
                if not row:
                    raise ValueError(f"Finding {finding_id} not found or access denied.")
                finding = row[0]
                contract = row[1]
                analysis_id = finding.analysis_id
                if not resolved_project_id and row[2]:
                    resolved_project_id = row[2]

            if not contract and contract_id:
                c_query = select(Contract).where(Contract.id == contract_id)
                c_res = await db.execute(c_query)
                contract = c_res.scalar_one_or_none()

            if not contract and finding and finding.contract_id:
                c_query = select(Contract).where(Contract.id == finding.contract_id)
                c_res = await db.execute(c_query)
                contract = c_res.scalar_one_or_none()

            # Fallback contract lookup from analysis
            if not contract and analysis_id:
                from app.models.entities import Analysis
                a_query = select(Analysis).where(Analysis.id == analysis_id)
                a_res = await db.execute(a_query)
                analysis_obj = a_res.scalar_one_or_none()
                if analysis_obj and analysis_obj.contract_id:
                    c_query = select(Contract).where(Contract.id == analysis_obj.contract_id)
                    c_res = await db.execute(c_query)
                    contract = c_res.scalar_one_or_none()
                if analysis_obj and not resolved_project_id:
                    resolved_project_id = analysis_obj.project_id

            if not contract or not contract.source_code:
                raise ValueError("Target Solidity contract source code could not be resolved.")

            # Create initial DB entry
            execution = TestExecution(
                analysis_id=analysis_id or getattr(finding, "analysis_id", "00000000-0000-0000-0000-000000000000"),
                finding_id=finding.id if finding else "00000000-0000-0000-0000-000000000000",
                user_id=user_id,
                incident_id=incident_id,
                test_framework="foundry",
                status="queued",
                result_state="INCONCLUSIVE",
                started_at=get_utc_now(),
            )
            db.add(execution)
            await db.commit()
            await db.refresh(execution)

            replay_id = execution.id

            # Initialize memory tracker
            self._jobs[replay_id] = {
                "id": replay_id,
                "user_id": user_id,
                "project_id": resolved_project_id,
                "contract_id": contract.id,
                "finding_id": finding.id if finding else None,
                "status": "queued",
                "stage": "initializing",
                "progress_percent": 5,
                "cancel_requested": False,
                "result_state": "INCONCLUSIVE",
                "verdict_badge": "INCONCLUSIVE",
                "deployed_contract_address": None,
                "deployment_transaction_hash": None,
                "gas_used": None,
                "duration_ms": 0,
                "traces": [],
                "structured_traces": [],
                "report": None,
                "markdown_report": "",
                "stdout": "",
                "stderr": "",
                "error_message": None,
                "started_at": get_utc_now(),
                "completed_at": None,
            }

            # Fire and forget asynchronous background runner
            asyncio.create_task(
                self._execute_workflow(
                    replay_id=replay_id,
                    user_id=user_id,
                    project_id=resolved_project_id or "",
                    contract_source=contract.source_code,
                    contract_name=contract.file_name or "TargetContract",
                    finding=finding,
                    custom_harness=custom_harness,
                    compiler_version=compiler_version,
                )
            )

            return execution

    async def _execute_workflow(
        self,
        replay_id: str,
        user_id: str,
        project_id: str,
        contract_source: str,
        contract_name: str,
        finding: Optional[Finding],
        custom_harness: Optional[str],
        compiler_version: str,
    ) -> None:
        """
        Executes the full staged replay workflow with Anvil and Foundry.
        """
        start_time = time.time()
        job = self._jobs[replay_id]
        job["status"] = "running"
        clean_contract_name = foundry_runner._find_primary_contract_name(contract_source, contract_name or "TargetContract")
        job["contract_name"] = clean_contract_name
        vulnerability_type = finding.vulnerability_type if finding else "Reentrancy"

        anvil_node: Optional[AnvilInstance] = None

        try:
            # ── Stage 1: Initializing & Validation (10%) ──────────────────
            job["stage"] = "initializing"
            job["progress_percent"] = 10
            await asyncio.sleep(0.1)

            if job.get("cancel_requested"):
                return

            # ── Stage 2: Compilation & Bytecode Generation (25%) ──────────
            job["stage"] = "compiling"
            job["progress_percent"] = 25

            comp_result = None
            try:
                comp_result = contract_deployment_service.compile_contract(
                    source_code=contract_source,
                    contract_name=clean_contract_name,
                    compiler_version=compiler_version,
                )
            except Exception as e:
                logger.warning(f"Deployment compilation warning: {e}")

            if job.get("cancel_requested"):
                return

            # ── Stage 3: Booting Ephemeral Anvil Node (45%) ────────────────
            job["stage"] = "booting_evm"
            job["progress_percent"] = 45

            deployment_info: Dict[str, Any] = {}
            if comp_result and anvil_manager.is_anvil_available():
                try:
                    anvil_node = await anvil_manager.launch_instance()
                    job["stage"] = "deploying"
                    job["progress_percent"] = 60

                    # ── Stage 4: Deploying to Local EVM (60%) ───────────────
                    dep_res: DeploymentResult = await contract_deployment_service.deploy_contract(
                        rpc_url=anvil_node.rpc_url,
                        source_code=contract_source,
                        contract_name=clean_contract_name,
                        compiler_version=compiler_version,
                    )
                    if dep_res.success:
                        job["deployed_contract_address"] = dep_res.contract_address
                        job["deployment_transaction_hash"] = dep_res.transaction_hash
                        deployment_info = {
                            "contract_address": dep_res.contract_address,
                            "transaction_hash": dep_res.transaction_hash,
                            "gas_used": dep_res.gas_used,
                            "block_number": dep_res.block_number,
                            "rpc_url": anvil_node.rpc_url,
                        }
                except Exception as e:
                    logger.warning(f"Local Anvil deployment skipped/failed: {e}")

            if job.get("cancel_requested"):
                return

            # ── Stage 5: Security Test Scenario Execution (75%) ───────────
            job["stage"] = "executing_test"
            job["progress_percent"] = 75

            run_res = await foundry_runner.execute_exploit_replay(
                contract_source=contract_source,
                vulnerability_type=vulnerability_type,
                contract_name=clean_contract_name,
                custom_harness=custom_harness,
                compiler_version=compiler_version,
                timeout_seconds=30,
            )

            if job.get("cancel_requested"):
                return

            # ── Stage 6: Trace Analysis & Normalization (90%) ─────────────
            job["stage"] = "analyzing_traces"
            job["progress_percent"] = 90

            raw_trace = run_res.get("stdout") or run_res.get("execution_trace") or ""
            structured_traces = transaction_trace_service.parse_forge_traces(raw_trace)
            traces_dict = [t.to_dict() for t in structured_traces]

            duration_ms = int((time.time() - start_time) * 1000)
            result_state = run_res.get("result_state", "INCONCLUSIVE")
            gas_used = run_res.get("gas_used")

            # ── Stage 7: Report Generation & Completion (100%) ────────────
            finding_dict = None
            if finding:
                affected_fn = finding.affected_function
                if not affected_fn or affected_fn == "None":
                    title = finding.title or ""
                    desc = getattr(finding, "description", "") or ""
                    m = re.search(r"'([A-Za-z0-9_]+)'", title) or re.search(r'\b[A-Za-z0-9_]+\.([A-Za-z0-9_]+)\(', desc)
                    if m:
                        affected_fn = m.group(1)
                    elif "withdraw" in contract_source.lower():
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
                traces=structured_traces,
                deployment_details=deployment_info,
                result_state=result_state,
                raw_stdout=raw_trace,
                total_gas=gas_used,
            )

            report_dict = replay_report_service.generate_report(
                replay_id=replay_id,
                project_id=project_id,
                contract_name=clean_contract_name,
                result_state=result_state,
                execution_environment="foundry+anvil",
                duration_ms=duration_ms,
                finding_details=finding_dict,
                deployment_details=deployment_info,
                transaction_metrics=tx_metrics,
                traces=traces_dict,
                raw_stdout=run_res.get("stdout"),
                raw_stderr=run_res.get("stderr"),
                error_message=run_res.get("error_message"),
            )

            job["status"] = "failed" if result_state == "TEST_EXECUTION_FAILED" else "completed"
            job["stage"] = "completed"
            job["progress_percent"] = 100
            job["result_state"] = result_state
            job["verdict_badge"] = report_dict["verdict_badge"]
            job["gas_used"] = gas_used
            job["duration_ms"] = duration_ms
            job["stdout"] = run_res.get("stdout")
            job["stderr"] = run_res.get("stderr")
            job["error_message"] = run_res.get("error_message")
            job["structured_traces"] = traces_dict
            job["report"] = report_dict
            job["markdown_report"] = report_dict["markdown_report"]
            job["completed_at"] = get_utc_now()

            # Update Database
            async with AsyncSessionLocal() as db:
                exec_q = select(TestExecution).where(TestExecution.id == replay_id)
                exec_row = await db.execute(exec_q)
                db_exec = exec_row.scalar_one_or_none()
                if db_exec:
                    db_exec.status = "completed" if result_state in ("REPRODUCED", "NOT_REPRODUCED", "INCONCLUSIVE") else "failed"
                    db_exec.result_state = result_state
                    trace_payload = raw_trace
                    if deployment_info and deployment_info.get("contract_address"):
                        header = f"/* METADATA: {json.dumps(deployment_info)} */\n"
                        trace_payload = header + raw_trace
                    db_exec.execution_trace = trace_payload
                    db_exec.gas_used = gas_used
                    db_exec.error_message = run_res.get("error_message")
                    db_exec.completed_at = get_utc_now()

                if finding and result_state in ("REPRODUCED", "NOT_REPRODUCED"):
                    find_q = select(Finding).where(Finding.id == finding.id)
                    find_row = await db.execute(find_q)
                    db_finding = find_row.scalar_one_or_none()
                    if db_finding:
                        if result_state == "REPRODUCED":
                            db_finding.verification_status = "verified"
                        elif result_state == "NOT_REPRODUCED":
                            db_finding.verification_status = "disproved"

                await db.commit()

        except Exception as e:
            logger.error(f"Replay execution error for {replay_id}: {e}", exc_info=True)
            job["status"] = "failed"
            job["stage"] = "failed"
            job["error_message"] = str(e)
            job["completed_at"] = get_utc_now()

            async with AsyncSessionLocal() as db:
                exec_q = select(TestExecution).where(TestExecution.id == replay_id)
                exec_row = await db.execute(exec_q)
                db_exec = exec_row.scalar_one_or_none()
                if db_exec:
                    db_exec.status = "failed"
                    db_exec.result_state = "FAILED"
                    db_exec.error_message = str(e)
                    db_exec.completed_at = get_utc_now()
                    await db.commit()

        finally:
            if anvil_node:
                anvil_node.stop()


# Global singleton instance
replay_service = ReplayService()

