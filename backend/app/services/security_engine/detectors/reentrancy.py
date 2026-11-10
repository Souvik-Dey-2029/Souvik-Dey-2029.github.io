"""
Reentrancy Vulnerability Detectors (Family A)
Detects Checks-Effects-Interactions (CEI) violations, cross-function state sharing,
and read-only reentrancy vulnerabilities.
"""

import re
import uuid
from typing import List, Dict, Any
from ..detector_registry import BaseDetector, DetectorRegistry, SecurityFinding, FindingEvidence
from ..cfg_engine import ControlFlowGraphEngine

@DetectorRegistry.register
class ReentrancyCEIDetector(BaseDetector):
    detector_id = "reentrancy_cei_violation"
    name = "Reentrancy Checks-Effects-Interactions (CEI) Violation"
    category = "reentrancy"
    default_severity = "high"
    default_confidence = 0.95
    positive_fixture = "VulnerableReentrancy.sol"
    negative_fixture = "SecureReentrancy.sol"
    description = "State variables are modified after an untrusted external call, allowing reentrant control flow hijacking."
    recommendation = "Apply Checks-Effects-Interactions (CEI) pattern or use OpenZeppelin ReentrancyGuard nonReentrant modifier."

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                state_var_names = set(contract.state_variables.keys())

                for f_name, func in contract.functions.items():
                    # If function has nonReentrant modifier, skip
                    if any("reentrant" in m.lower() for m in func.modifiers):
                        continue

                    # Analyze CFG for execution sequencing
                    cfg = ControlFlowGraphEngine.build_cfg_for_function(
                        func_name=f_name,
                        contract_name=c_name,
                        body_source=func.body_source,
                        base_line=func.location.line_start if func.location else 1,
                        state_variable_names=state_var_names
                    )

                    if cfg.has_state_write_after_call and cfg.violating_writes:
                        first_violating = cfg.violating_writes[0]
                        line = first_violating.line_number
                        finding_id = f"reentrancy_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}"

                        findings.append(SecurityFinding(
                            id=finding_id,
                            title=f"Reentrancy CEI Violation in {c_name}.{f_name}()",
                            category=self.category,
                            severity="high" if func.mutability == "payable" or "call" in str(func.external_calls) else "medium",
                            confidence=self.default_confidence,
                            description=f"Function '{f_name}' performs external interactions prior to updating state variable(s). State modified on line {line}.",
                            recommendation=self.recommendation,
                            evidence=FindingEvidence(
                                file_path=unit.file_path,
                                line_start=line,
                                line_end=line,
                                statement=first_violating.statement,
                                detector_provenance=self.detector_id
                            ),
                            detector_id=self.detector_id,
                            affected_contract=c_name,
                            affected_function=f_name,
                            preconditions=[
                                f"Attacker calls {f_name}()",
                                "Target performs external call to msg.sender or arbitrary contract",
                                "Attacker callback re-enters contract before state update"
                            ],
                            exploitability=0.85,
                            economic_impact="critical",
                            remediation_guidance="Place all state mutations (effects) BEFORE any external transfers or calls (interactions)."
                        ))

        return findings

@DetectorRegistry.register
class ReadOnlyReentrancyDetector(BaseDetector):
    detector_id = "read_only_reentrancy"
    name = "Read-Only Reentrancy Vulnerability"
    category = "reentrancy"
    default_severity = "high"
    default_confidence = 0.85
    positive_fixture = "VulnerableReentrancy.sol"
    negative_fixture = "SecureReentrancy.sol"
    description = "A view function exposes contract state (such as price or exchange rate) that can be read mid-execution while transiently inconsistent."
    recommendation = "Ensure view functions reporting critical prices or exchange rates are protected or verify non-reentrancy on reading contracts."

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                has_external_transfers = any(
                    f.external_calls for f in contract.functions.values() if f.mutability in {"payable", "nonpayable"}
                )
                if not has_external_transfers:
                    continue

                # Check for public/external view functions computing valuation directly from raw contract balance
                for f_name, func in contract.functions.items():
                    if func.visibility in {"public", "external"} and func.mutability == "view":
                        if "address(this).balance" in func.body_source and re.search(r'(price|rate|valuation|balance)', f_name.lower()):
                            line = func.location.line_start if func.location else 1
                            findings.append(SecurityFinding(
                                id=f"ro_reentrancy_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                                title=f"Potential Read-Only Reentrancy in {c_name}.{f_name}()",
                                category=self.category,
                                severity="high",
                                confidence=self.default_confidence,
                                description=f"View function '{f_name}' calculates valuation or balances that can be queried mid-transaction during external callbacks.",
                                recommendation=self.recommendation,
                                evidence=FindingEvidence(
                                    file_path=unit.file_path,
                                    line_start=line,
                                    line_end=line,
                                    statement=f"function {f_name}() {func.visibility} view",
                                    detector_provenance=self.detector_id
                                ),
                                detector_id=self.detector_id,
                                affected_contract=c_name,
                                affected_function=f_name,
                                preconditions=["External contract queries state while another transaction is inside an active callback"],
                                exploitability=0.7,
                                economic_impact="high",
                                remediation_guidance="Guard critical view functions or enforce reentrancy checks on read operations."
                            ))

        return findings
