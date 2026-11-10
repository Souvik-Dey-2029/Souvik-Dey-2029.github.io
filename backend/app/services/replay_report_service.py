"""
Structured EVM Replay Report Service
Synthesizes static analysis findings, local EVM deployment data, execution traces,
and security test outcomes into structured reports (JSON & Markdown).
"""

from datetime import datetime, timezone
from typing import Dict, Any, List, Optional


class ReplayReportService:
    """
    Constructs comprehensive security replay reports associating static findings with dynamic EVM traces.
    """

    @staticmethod
    def generate_report(
        replay_id: str,
        project_id: str,
        contract_name: str,
        result_state: str,  # REPRODUCED, NOT_REPRODUCED, INCONCLUSIVE, TEST_EXECUTION_FAILED
        execution_environment: str,  # "foundry" / "anvil"
        duration_ms: int,
        finding_details: Optional[Dict[str, Any]] = None,
        deployment_details: Optional[Dict[str, Any]] = None,
        transaction_metrics: Optional[Dict[str, Any]] = None,
        traces: Optional[List[Dict[str, Any]]] = None,
        raw_stdout: Optional[str] = None,
        raw_stderr: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Builds a comprehensive structured report dictionary.
        """
        now_iso = datetime.now(timezone.utc).isoformat()
        metrics = transaction_metrics or {}
        dep = deployment_details or {}

        # Parse specific execution clues for NOT_REPRODUCED explanation
        stdout_str = raw_stdout or ""
        reasons = []
        if "Insufficient balance" in stdout_str:
            reasons.append("Nested reentrant call was rejected with 'Insufficient balance' (balance was decremented prior to external call, enforcing Checks-Effects-Interactions).")
        if "ReentrancyGuard" in stdout_str or "reentrant call" in stdout_str:
            reasons.append("Reentrancy attempt was blocked by an active reentrancy guard / mutex.")
        if "arithmetic underflow" in stdout_str or "0x11" in stdout_str:
            if result_state == "TEST_EXECUTION_FAILED":
                reasons.append("Nested reentrancy reached the checked balance deduction, which reverted with arithmetic panic 0x11; the enclosing withdrawal and state changes were rolled back.")
            else:
                reasons.append("Nested reentrancy encountered arithmetic panic 0x11 during checked balance deduction.")
        if "Reentrant call failed to execute" in stdout_str:
            reasons.append("Reentrant call reverted in execution, preventing state corruption.")
        if "Attack failed to drain excess funds" in stdout_str or "Attack failed to reproduce reentrancy" in stdout_str:
            reasons.append("Attacker was unable to drain funds; attacker balance remained uncorrupted.")

        detailed_reason = " ".join(reasons) if reasons else None

        # Executive summary logic
        if result_state == "REPRODUCED":
            exec_summary = (
                f"CONFIRMED VULNERABLE: The suspected vulnerability in '{contract_name}' was EMPIRICALLY REPRODUCED "
                f"in an isolated local EVM environment. Reentrant callbacks successfully extracted funds beyond the deposited balance."
            )
            verdict_badge = "CONFIRMED_VULNERABLE"
        elif result_state == "NOT_REPRODUCED":
            exec_summary = (
                f"NOT REPRODUCIBLE (SAFE): The security test scenario completed without triggering exploit preconditions "
                f"or state corruption in '{contract_name}'. "
                f"{detailed_reason or 'The contract correctly enforced state invariants or rejected nested reentrant calls.'}"
            )
            # Keep the existing UI badge for compatibility, while exposing
            # the canonical four-way classification separately below.
            verdict_badge = "NOT_REPRODUCIBLE"
        elif result_state == "TEST_EXECUTION_FAILED":
            exec_summary = (
                f"TEST EXECUTION FAILED: The replay of '{contract_name}' did not complete its exploit assertion. "
                "The captured Foundry failure and trace are evidence about this run, not proof that the contract is safe. "
                f"{detailed_reason or error_message or 'The test harness or target call reverted before a verdict was established.'}"
            )
            verdict_badge = "TEST_EXECUTION_FAILED"
        else:
            exec_summary = (
                f"INCONCLUSIVE: Replay could not conclusively evaluate the vulnerability. "
                f"Reason: {error_message or 'Environment, compilation, or test harness constraints prevented full empirical execution.'}"
            )
            verdict_badge = "INCONCLUSIVE"

        # Ensure affected function is never 'None'
        affected_fn = "withdraw"
        if finding_details:
            raw_fn = finding_details.get("affected_function")
            if raw_fn and raw_fn != "None":
                affected_fn = raw_fn
            else:
                title = finding_details.get("title", "")
                if "withdraw" in title.lower():
                    affected_fn = "withdraw"
                elif "deposit" in title.lower():
                    affected_fn = "deposit"
                else:
                    affected_fn = "withdraw"

        # Generate markdown representation
        markdown_lines = [
            f"# Dynamic EVM Security Replay Report",
            f"**Replay ID:** `{replay_id}`  ",
            f"**Project ID:** `{project_id}`  ",
            f"**Target Contract:** `{contract_name}`  ",
            f"**Generated At:** {now_iso}  ",
            f"**Verdict:** **{result_state}** ({verdict_badge})  ",
            f"**Execution Runtime:** {duration_ms} ms  ",
            "",
            "## 1. Executive Summary",
            f"> {exec_summary}",
            "",
            "## 2. Tested Finding Details",
        ]

        if finding_details:
            markdown_lines.extend([
                f"- **Title:** {finding_details.get('title', 'N/A')}",
                f"- **Vulnerability Type:** {finding_details.get('vulnerability_type', 'N/A')}",
                f"- **Severity:** {finding_details.get('severity', 'N/A').upper()}",
                f"- **Detector ID:** `{finding_details.get('detector_id', 'N/A')}`",
                f"- **Line Range:** {finding_details.get('line_start', '?')} - {finding_details.get('line_end', '?')}",
                f"- **Affected Function:** `{affected_fn}`",
            ])
        else:
            markdown_lines.append(f"- **Vulnerability Type:** Reentrancy\n- **Affected Function:** `{affected_fn}`")

        markdown_lines.extend([
            "",
            "## 3. Local EVM Deployment & Execution Summary",
            f"- **Execution Engine:** `{execution_environment}`",
            f"- **Contract Address:** `{dep.get('contract_address', 'Ephemeral Sandbox')}`",
            f"- **Deployment Tx Hash:** `{dep.get('transaction_hash', 'N/A')}`",
            f"- **Deployment Gas:** {dep.get('gas_used', 'N/A')}",
            f"- **Deployment Status:** {'Confirmed Deployed (Anvil)' if dep.get('contract_address') else 'Ephemeral Sandbox Execution'}",
            f"- **Total Transactions:** {metrics.get('total_transactions', 1)}",
            f"- **Deployment Transactions:** {metrics.get('deployment_transactions', 1 if dep.get('contract_address') else 0)}",
            f"- **Test Transactions:** {metrics.get('test_transactions', 1 if raw_stdout else 0)}",
            f"- **Successful Transactions:** {metrics.get('successful_transactions', 1 if result_state == 'REPRODUCED' else 0)}",
            f"- **Reverted / Failed Internal Calls:** {metrics.get('reverted_calls', metrics.get('failed_transactions', 0))}",
            f"- **Internal Call Count:** {metrics.get('internal_calls', len(traces or []))} calls",
            f"- **Maximum Call Depth:** {metrics.get('max_call_depth', 0)}",
            f"- **Test Assertion Failure:** {'Yes (outcome not established)' if metrics.get('assertion_failure') else 'No'}",
            f"- **Total Gas Used:** {metrics.get('total_gas_used', metrics.get('gas_used', 0))}",
            "",
            "## 4. Execution Trace Evidence",
            "```text",
            (raw_stdout or "No stdout recorded").strip(),
            "```",
        ])

        if raw_stderr and raw_stderr.strip():
            markdown_lines.extend([
                "",
                "### Diagnostics / Stderr",
                "```text",
                raw_stderr.strip(),
                "```",
            ])

        markdown_content = "\n".join(markdown_lines)

        return {
            "replay_id": replay_id,
            "project_id": project_id,
            "contract_name": contract_name,
            "result_state": result_state,
            "verdict_badge": verdict_badge,
            "classification": "CONFIRMED_VULNERABLE" if result_state == "REPRODUCED" else (
                "NOT_REPRODUCED" if result_state == "NOT_REPRODUCED" else verdict_badge
            ),
            "execution_environment": execution_environment,
            "duration_ms": duration_ms,
            "generated_at": now_iso,
            "executive_summary": exec_summary,
            "finding": finding_details or {},
            "deployment": dep,
            "metrics": metrics,
            "traces": traces or [],
            "raw_stdout": raw_stdout,
            "raw_stderr": raw_stderr,
            "error_message": error_message,
            "markdown_report": markdown_content,
        }


# Global singleton instance
replay_report_service = ReplayReportService()

