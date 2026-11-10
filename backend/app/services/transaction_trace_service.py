"""
EVM Transaction Trace & Security Test Execution Service
Executes controlled security tests against local EVM / Foundry environments,
capturing detailed call traces, state changes, revert reasons, and gas usage.
"""

import re
import json
import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field, asdict
from web3 import Web3

logger = logging.getLogger("exploitreplay.traces")


@dataclass
class TraceStep:
    depth: int
    call_type: str  # CALL, STATICCALL, DELEGATECALL, CREATE, CREATE2
    caller: str
    target: str
    value_eth: str = "0"
    function_name: str = ""
    gas_used: Optional[int] = None
    status: str = "SUCCESS"  # SUCCESS | REVERTED
    revert_reason: Optional[str] = None
    subcalls: List["TraceStep"] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["subcalls"] = [s.to_dict() if isinstance(s, TraceStep) else s for s in self.subcalls]
        return d


@dataclass
class TransactionExecutionRecord:
    tx_hash: str
    block_number: int
    from_address: str
    to_address: str
    value_eth: str
    gas_used: int
    status: str  # "SUCCESS" | "FAILED"
    revert_reason: Optional[str] = None
    logs: List[Dict[str, Any]] = field(default_factory=list)
    trace: Optional[TraceStep] = None


class TransactionTraceService:
    """
    Normalizes EVM execution traces and executes controlled security test scenarios.
    """

    @staticmethod
    def parse_forge_traces(raw_trace_output: str) -> List[TraceStep]:
        """
        Parses Forge -vvv/-vvvv hierarchical call traces into structured TraceStep trees.
        Example Forge line:
          [28123] EtherVault::withdraw(1000)
            ├─ [0] Attacker::fallback() [revert]
            │   └─ ← [Revert] ReentrancyGuard: reentrant call
            └─ ← [Revert] Failed
        """
        if not raw_trace_output:
            return []

        steps: List[TraceStep] = []
        stack: List[tuple[int, TraceStep]] = []  # (indent_level, step)

        lines = raw_trace_output.splitlines()
        # Forge emits genuine UTF-8 box-drawing characters. Keep the legacy
        # parser above for compatibility, then use this normalized pattern for
        # current output and persisted traces.
        trace_line_pattern = re.compile(
            r'^(?P<indent>[\s\u2502\u251c\u2514\u2500]*)(?:\[(?P<gas>\d+)\]\s+)?'
            r'(?P<caller>[A-Za-z0-9_$.-]+)::(?P<fn>[A-Za-z0-9_$.-]+)'
            r'(?:\{(?P<call_opts>.*?)\})?\((?P<args>.*?)\)'
            r'(?:\s+\[(?P<status>revert|return)\])?'
        )
        trace_line_pattern = re.compile(
            r'^(?P<indent>[│\s├└─]*)(?:\[(?P<gas>\d+)\]\s+)?(?P<caller>[A-Za-z0-9_]+)::(?P<fn>[A-Za-z0-9_]+)(?:\{(?P<call_opts>.*?)\})?\((?P<args>.*?)\)(?:\s+\[(?P<status>revert|return)\])?'
        )
        # Override the legacy pattern above with the UTF-8-safe form.
        trace_line_pattern = re.compile(
            r'^(?P<indent>[\s\u2502\u251c\u2514\u2500]*)(?:\[(?P<gas>\d+)\]\s+)?'
            r'(?P<caller>[A-Za-z0-9_$.-]+)::(?P<fn>[A-Za-z0-9_$.-]+)'
            r'(?:\{(?P<call_opts>.*?)\})?\((?P<args>.*?)\)'
            r'(?:\s+\[(?P<status>revert|return)\])?'
        )
        revert_pattern = re.compile(r'\[Revert\]\s*(?P<reason>.*)')
        return_pattern = re.compile(r'←\s+\[(?P<status>Revert|Return|Stop)\]\s*(?P<reason>.*)')

        for line in lines:
            m = trace_line_pattern.search(line)
            if m:
                indent = len(m.group("indent") or "")
                gas = int(m.group("gas")) if m.group("gas") else None
                caller = m.group("caller")
                fn = m.group("fn")
                is_revert = (m.group("status") or "").lower() == "revert"

                step = TraceStep(
                    depth=indent // 2,
                    call_type="CALL",
                    caller=caller,
                    target=caller,
                    function_name=f"{fn}({m.group('args') or ''})",
                    gas_used=gas,
                    status="REVERTED" if is_revert else "SUCCESS",
                )
                step.depth = indent // 4
                value_match = re.search(r"value:\s*([^,}]+)", m.group("call_opts") or "")
                if value_match:
                    step.value_eth = value_match.group(1).strip()

                # Maintain tree hierarchy
                while stack and stack[-1][0] >= indent:
                    stack.pop()

                if stack:
                    stack[-1][1].subcalls.append(step)
                else:
                    steps.append(step)

                stack.append((indent, step))
            else:
                # Forge emits a return arrow at the same visual indentation as
                # the call that is returning. Use it to close the matching
                # frame, rather than attaching the reason to the deepest child.
                return_match = return_pattern.search(line)
                if return_match and stack:
                    arrow_indent = line.index("←")
                    candidate_index = next(
                        (
                            index
                            for index in range(len(stack) - 1, -1, -1)
                            if stack[index][0] <= arrow_indent
                        ),
                        len(stack) - 1,
                    )
                    candidate = stack[candidate_index][1]
                    status = return_match.group("status").lower()
                    reason = return_match.group("reason").strip()
                    if status == "revert":
                        candidate.status = "REVERTED"
                        candidate.revert_reason = reason or None
                    stack = stack[:candidate_index]
                else:
                    # Preserve support for abbreviated or legacy revert lines.
                    rm = revert_pattern.search(line)
                    if rm and stack:
                        stack[-1][1].revert_reason = rm.group("reason").strip()
                        stack[-1][1].status = "REVERTED"

        return steps

    @staticmethod
    def compute_trace_metrics(
        traces: List[TraceStep],
        deployment_details: Optional[Dict[str, Any]] = None,
        result_state: str = "INCONCLUSIVE",
        raw_stdout: Optional[str] = None,
        total_gas: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Calculates honest execution accounting:
        - Deployment transactions
        - Successful calls vs Reverted calls
        - Internal call depth
        - Test assertion failure detection
        """
        dep = deployment_details or {}
        has_deployment = bool(dep.get("contract_address"))
        dep_gas = dep.get("gas_used") or 0

        total_calls = 0
        successful_calls = 0
        reverted_calls = 0
        internal_calls = 0

        def traverse(steps: List[TraceStep], is_root: bool = False):
            nonlocal total_calls, successful_calls, reverted_calls, internal_calls
            for s in steps:
                total_calls += 1
                if not is_root:
                    internal_calls += 1
                if s.status == "REVERTED":
                    reverted_calls += 1
                else:
                    successful_calls += 1
                if s.subcalls:
                    traverse(s.subcalls, is_root=False)

        traverse(traces, is_root=True)

        max_call_depth = 0
        def collect_depth(steps: List[TraceStep]) -> None:
            nonlocal max_call_depth
            for step in steps:
                max_call_depth = max(max_call_depth, step.depth)
                collect_depth(step.subcalls)
        collect_depth(traces)

        assertion_failure = False
        assertion_reason = None
        stdout_str = raw_stdout or ""
        if "[FAIL" in stdout_str:
            assertion_failure = True
            m = re.search(r'\[FAIL[.:]?\s*(?:Reason:\s*)?(.*?)\]', stdout_str)
            if m:
                assertion_reason = m.group(1).strip()

        deployment_tx_count = 1 if has_deployment else 0
        test_tx_count = 1 if traces or stdout_str else 0

        # Successful transactions: deployment succeeds + test completed without EVM panic
        successful_txs = deployment_tx_count + (1 if result_state == "REPRODUCED" else 0)
        failed_txs = 1 if result_state in ("FAILED", "TEST_EXECUTION_FAILED") else 0

        return {
            "deployment_transactions": deployment_tx_count,
            "test_transactions": test_tx_count,
            "total_transactions": deployment_tx_count + test_tx_count,
            "successful_transactions": successful_txs,
            "failed_transactions": failed_txs,
            "total_calls": total_calls + deployment_tx_count,
            "successful_calls": successful_calls + deployment_tx_count,
            "reverted_calls": reverted_calls,
            "internal_calls": internal_calls,
            "max_call_depth": max_call_depth,
            "assertion_failure": assertion_failure,
            "assertion_reason": assertion_reason,
            "total_gas_used": total_gas or dep_gas,
            "deployment_gas": dep_gas,
        }

    async def collect_anvil_traces(
        self,
        rpc_url: str,
        tx_hashes: List[str],
    ) -> List[TransactionExecutionRecord]:
        """
        Queries receipts and transaction debug details from local Anvil node.
        """
        records: List[TransactionExecutionRecord] = []
        w3 = Web3(Web3.HTTPProvider(rpc_url))
        if not w3.is_connected():
            return records

        for tx_hash in tx_hashes:
            try:
                receipt = w3.eth.get_transaction_receipt(tx_hash)
                tx = w3.eth.get_transaction(tx_hash)

                status = "SUCCESS" if receipt.status == 1 else "FAILED"
                revert_reason = None

                if status == "FAILED":
                    try:
                        # Re-execute via eth_call to get revert reason
                        w3.eth.call(
                            {
                                "from": tx["from"],
                                "to": tx["to"],
                                "data": tx["input"],
                                "value": tx["value"],
                                "gas": tx["gas"],
                                "gasPrice": tx.get("gasPrice"),
                            },
                            receipt.blockNumber - 1,
                        )
                    except Exception as call_err:
                        revert_reason = str(call_err)

                # Format logs
                logs = []
                for log in receipt.logs:
                    logs.append(
                        {
                            "address": log.address,
                            "topics": [t.hex() for t in log.topics],
                            "data": log.data.hex() if hasattr(log.data, "hex") else str(log.data),
                        }
                    )

                root_step = TraceStep(
                    depth=0,
                    call_type="CALL",
                    caller=tx["from"],
                    target=tx["to"] or receipt.contractAddress or "",
                    value_eth=str(w3.from_wei(tx["value"], "ether")),
                    gas_used=receipt.gasUsed,
                    status=status,
                    revert_reason=revert_reason,
                )

                records.append(
                    TransactionExecutionRecord(
                        tx_hash=tx_hash,
                        block_number=receipt.blockNumber,
                        from_address=tx["from"],
                        to_address=tx["to"] or receipt.contractAddress or "",
                        value_eth=str(w3.from_wei(tx["value"], "ether")),
                        gas_used=receipt.gasUsed,
                        status=status,
                        revert_reason=revert_reason,
                        logs=logs,
                        trace=root_step,
                    )
                )
            except Exception as e:
                logger.warning(f"Failed to collect trace for {tx_hash}: {e}")

        return records


# Global singleton instance
transaction_trace_service = TransactionTraceService()
