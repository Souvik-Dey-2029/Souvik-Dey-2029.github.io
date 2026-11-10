"""
Denial of Service & Availability Detectors (Family F)
Detects unbounded loops over dynamic arrays and push-payment DoS patterns.
"""

import re
import uuid
from typing import List, Dict, Any
from ..detector_registry import BaseDetector, DetectorRegistry, SecurityFinding, FindingEvidence

@DetectorRegistry.register
class PushPaymentDoSDetector(BaseDetector):
    detector_id = "push_payment_dos"
    name = "Push Payment Denial of Service"
    category = "dos"
    default_severity = "high"
    default_confidence = 0.95
    positive_fixture = "VulnerableDoS.sol"
    negative_fixture = "SecureDoS.sol"
    description = "Transferring Ether or tokens to multiple recipients in a loop allows a single reverting recipient to permanently lock execution for everyone."
    recommendation = "Convert to a pull-payment pattern (withdrawal pattern) where recipients independently claim their funds."

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                for f_name, func in contract.functions.items():
                    # Check loop containing transfer/call
                    loop_match = re.search(r'\b(for|while)\s*\([^)]*\)\s*\{([^}]*)\}', func.body_source)
                    if loop_match:
                        loop_body = loop_match.group(2)
                        if re.search(r'\.(transfer|send|call\s*\{value:)', loop_body):
                            line = (func.location.line_start if func.location else 1) + func.body_source[:loop_match.start()].count("\n")
                            findings.append(SecurityFinding(
                                id=f"push_dos_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                                title=f"Push-Payment Denial of Service in {c_name}.{f_name}()",
                                category=self.category,
                                severity="high",
                                confidence=self.default_confidence,
                                description=f"Function '{f_name}' on line {line} executes external transfers inside a loop. If any recipient reverts, the transaction fails completely.",
                                recommendation=self.recommendation,
                                evidence=FindingEvidence(
                                    file_path=unit.file_path,
                                    line_start=line,
                                    line_end=line,
                                    statement=loop_match.group(1),
                                    detector_provenance=self.detector_id
                                ),
                                detector_id=self.detector_id,
                                affected_contract=c_name,
                                affected_function=f_name,
                                preconditions=["At least one recipient contract rejects Ether or reverts"],
                                exploitability=0.85,
                                economic_impact="high",
                                remediation_guidance="Adopt pull-over-push: store claimable balances and let users call a withdraw() function."
                            ))

        return findings

@DetectorRegistry.register
class UnboundedLoopDetector(BaseDetector):
    detector_id = "unbounded_loop_gas_limit"
    name = "Unbounded Loop Over Dynamic Array"
    category = "dos"
    default_severity = "medium"
    default_confidence = 0.85
    positive_fixture = "VulnerableDoS.sol"
    negative_fixture = "SecureDoS.sol"
    description = "Iterating over dynamic state arrays without an upper pagination bound risks exceeding the block gas limit."
    recommendation = "Introduce pagination parameters (offset, limit) to bound loop iterations."

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                for f_name, func in contract.functions.items():
                    # Match for (uint i = 0; i < array.length; i++)
                    loop_matches = list(re.finditer(r'for\s*\([^;]+;\s*([A-Za-z0-9_]+)\s*<\s*([A-Za-z0-9_]+)\.length', func.body_source))
                    for m in loop_matches:
                        arr_name = m.group(2).strip()
                        if arr_name in contract.state_variables:
                            line = (func.location.line_start if func.location else 1) + func.body_source[:m.start()].count("\n")
                            findings.append(SecurityFinding(
                                id=f"unbounded_loop_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                                title=f"Unbounded Loop on {arr_name}.length in {c_name}.{f_name}()",
                                category=self.category,
                                severity="medium",
                                confidence=self.default_confidence,
                                description=f"Loop on line {line} iterates over dynamic state array '{arr_name}'. Growing length can exceed block gas limits.",
                                recommendation=self.recommendation,
                                evidence=FindingEvidence(
                                    file_path=unit.file_path,
                                    line_start=line,
                                    line_end=line,
                                    statement=m.group(0),
                                    detector_provenance=self.detector_id
                                ),
                                detector_id=self.detector_id,
                                affected_contract=c_name,
                                affected_function=f_name,
                                preconditions=["Array grows large through repeated deposits or user registrations"],
                                exploitability=0.6,
                                economic_impact="medium",
                                remediation_guidance="Implement pagination: function getItems(uint offset, uint limit) external view."
                            ))

        return findings
