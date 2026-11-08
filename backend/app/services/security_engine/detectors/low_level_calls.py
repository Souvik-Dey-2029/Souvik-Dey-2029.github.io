"""
External Calls & Low-Level Execution Detectors (Family D)
Detects unchecked low-level calls and dangerous arbitrary delegatecall targets.
"""

import re
import uuid
from typing import List, Dict, Any
from ..detector_registry import BaseDetector, DetectorRegistry, SecurityFinding, FindingEvidence

@DetectorRegistry.register
class UncheckedCallReturnDetector(BaseDetector):
    detector_id = "unchecked_low_level_call"
    name = "Unchecked Low-Level Call Return Value"
    category = "external_calls"
    default_severity = "high"
    default_confidence = 0.95
    positive_fixture = "VulnerableCalls.sol"
    negative_fixture = "SecureCalls.sol"
    description = "Low-level calls (.call, .send) return a boolean indicating success. Ignoring this return value silently fails and can corrupt accounting."
    recommendation = "Capture and check the boolean return value: (bool success, ) = target.call(...); require(success, 'Call failed');"

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                for f_name, func in contract.functions.items():
                    # Check for direct call without boolean assignment
                    # Pattern: target.call{...}(...); on its own line without (bool success, ) = ...
                    lines = func.body_source.splitlines()
                    for idx, line in enumerate(lines):
                        clean = line.strip()
                        if re.search(r'^[A-Za-z0-9_\.]+\.call\s*[\(\{]', clean) and not clean.startswith("(") and "=" not in clean:
                            line_no = (func.location.line_start if func.location else 1) + idx
                            findings.append(SecurityFinding(
                                id=f"unchecked_call_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                                title=f"Unchecked Low-Level Call in {c_name}.{f_name}()",
                                category=self.category,
                                severity="high",
                                confidence=self.default_confidence,
                                description=f"Line {line_no} executes an external low-level call without capturing or checking the boolean success return value.",
                                recommendation=self.recommendation,
                                evidence=FindingEvidence(
                                    file_path=unit.file_path,
                                    line_start=line_no,
                                    line_end=line_no,
                                    statement=clean,
                                    detector_provenance=self.detector_id
                                ),
                                detector_id=self.detector_id,
                                affected_contract=c_name,
                                affected_function=f_name,
                                preconditions=["External recipient reverts or exhausts gas during call"],
                                exploitability=0.75,
                                economic_impact="high",
                                remediation_guidance="Enforce return checking: (bool success, ) = recipient.call{value: amount}(''); require(success, 'Transfer failed');"
                            ))

        return findings

@DetectorRegistry.register
class ArbitraryDelegatecallDetector(BaseDetector):
    detector_id = "arbitrary_delegatecall"
    name = "Arbitrary Target in delegatecall"
    category = "external_calls"
    default_severity = "critical"
    default_confidence = 0.98
    positive_fixture = "VulnerableCalls.sol"
    negative_fixture = "SecureCalls.sol"
    description = "Executing delegatecall to a user-supplied or mutable address allows attackers to execute arbitrary code within the caller's storage context."
    recommendation = "Never execute delegatecall to untrusted addresses. Ensure delegatecall targets are immutable or controlled by strict governance."

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                for f_name, func in contract.functions.items():
                    delegate_matches = list(re.finditer(r'([A-Za-z0-9_]+)\.delegatecall', func.body_source))
                    for m in delegate_matches:
                        target = m.group(1).strip()
                        # If target is an immutable or constant state variable and function enforces owner auth, safe
                        is_trusted_var = (target in contract.state_variables and (contract.state_variables[target].is_immutable or contract.state_variables[target].is_constant))
                        has_auth = any("owner" in mod.lower() for mod in func.modifiers) or "msg.sender == owner" in func.body_source
                        if is_trusted_var and has_auth:
                            continue

                        line = (func.location.line_start if func.location else 1) + func.body_source[:m.start()].count("\n")
                        findings.append(SecurityFinding(
                            id=f"delegatecall_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                            title=f"Dangerous Arbitrary delegatecall in {c_name}.{f_name}()",
                            category=self.category,
                            severity="critical",
                            confidence=self.default_confidence,
                            description=f"Function '{f_name}' executes delegatecall to target '{target}' on line {line}. This grants target contract full storage and ether control.",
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
                            preconditions=["Attacker supplies malicious contract address to delegatecall endpoint"],
                            exploitability=1.0,
                            economic_impact="critical",
                            remediation_guidance="Hardcode trusted implementation address or guard with multi-sig governance."
                        ))

        return findings
