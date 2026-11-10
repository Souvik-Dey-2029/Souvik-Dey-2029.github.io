"""
Access Control & Authorization Detectors (Family B)
Detects unprotected privileged functions, unsafe tx.origin authentication,
and unprotected contract initialization.
"""

import re
import uuid
from typing import List, Dict, Any
from ..detector_registry import BaseDetector, DetectorRegistry, SecurityFinding, FindingEvidence

@DetectorRegistry.register
class UnprotectedPrivilegedFunctionDetector(BaseDetector):
    detector_id = "unprotected_privileged_function"
    name = "Missing Access Control on Privileged Function"
    category = "access_control"
    default_severity = "critical"
    default_confidence = 0.9
    positive_fixture = "VulnerableAccessControl.sol"
    negative_fixture = "SecureAccessControl.sol"
    description = "A privileged function that modifies critical contract state lacks authorization modifiers or caller verification."
    recommendation = "Add an authorization modifier such as 'onlyOwner' or verify 'require(msg.sender == owner)'."

    SENSITIVE_PATTERNS = [
        r'\bsetowner\b', r'\btransferownership\b', r'\bmint\b', r'\bkill\b',
        r'\bdestroy\b', r'\bwithdrawall\b', r'\bsetfeeto\b', r'\bsetadmin\b',
        r'\bupgrade\b', r'\bsetimplementation\b'
    ]

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                if contract.kind == "interface":
                    continue

                for f_name, func in contract.functions.items():
                    if func.visibility not in {"public", "external"} or func.is_constructor:
                        continue

                    # Check if function name matches sensitive admin patterns
                    is_sensitive_name = any(re.search(pat, f_name.lower()) for pat in self.SENSITIVE_PATTERNS)
                    has_owner_write = any("owner" in w["variable"].lower() or "admin" in w["variable"].lower() for w in func.state_writes)

                    if is_sensitive_name or has_owner_write:
                        # Check if function has authorization modifier
                        has_auth_mod = any(
                            "owner" in m.lower() or "auth" in m.lower() or "admin" in m.lower() or "role" in m.lower() or "initializ" in m.lower()
                            for m in func.modifiers
                        )
                        # Check if function body contains require(msg.sender == ...)
                        has_require_auth = bool(re.search(
                            r'require\s*\(\s*msg\.sender\s*==|if\s*\(\s*msg\.sender\s*!=',
                            func.body_source
                        ))

                        if not has_auth_mod and not has_require_auth:
                            line = func.location.line_start if func.location else 1
                            findings.append(SecurityFinding(
                                id=f"access_control_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                                title=f"Unprotected Privileged Function {c_name}.{f_name}()",
                                category=self.category,
                                severity="critical",
                                confidence=self.default_confidence,
                                description=f"Function '{f_name}' performs privileged state mutations or administrative actions without enforcing caller authorization.",
                                recommendation=self.recommendation,
                                evidence=FindingEvidence(
                                    file_path=unit.file_path,
                                    line_start=line,
                                    line_end=line,
                                    statement=f"function {f_name}() {func.visibility}",
                                    detector_provenance=self.detector_id
                                ),
                                detector_id=self.detector_id,
                                affected_contract=c_name,
                                affected_function=f_name,
                                preconditions=["Any untrusted caller invokes public/external endpoint directly"],
                                exploitability=1.0,
                                economic_impact="critical",
                                remediation_guidance="Apply OpenZeppelin Ownable/AccessControl and restrict invocation to authorized roles."
                            ))

        return findings

@DetectorRegistry.register
class TxOriginAuthDetector(BaseDetector):
    detector_id = "tx_origin_authorization"
    name = "Unsafe tx.origin Used for Authorization"
    category = "access_control"
    default_severity = "high"
    default_confidence = 0.98
    positive_fixture = "VulnerableAccessControl.sol"
    negative_fixture = "SecureAccessControl.sol"
    description = "Using tx.origin for authentication exposes the contract to phishing attacks via malicious intermediate contract calls."
    recommendation = "Replace 'tx.origin' with 'msg.sender' to authenticate direct message callers."

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                for f_name, func in contract.functions.items():
                    tx_match = re.search(r'\btx\.origin\s*(?:==|!=)', func.body_source)
                    if tx_match:
                        line = (func.location.line_start if func.location else 1) + func.body_source[:tx_match.start()].count("\n")
                        findings.append(SecurityFinding(
                            id=f"tx_origin_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                            title=f"Unsafe tx.origin Authorization in {c_name}.{f_name}()",
                            category=self.category,
                            severity="high",
                            confidence=self.default_confidence,
                            description=f"Function '{f_name}' evaluates tx.origin for authentication on line {line}. Phishing contracts can relay authorized calls.",
                            recommendation=self.recommendation,
                            evidence=FindingEvidence(
                                file_path=unit.file_path,
                                line_start=line,
                                line_end=line,
                                statement=tx_match.group(0),
                                detector_provenance=self.detector_id
                            ),
                            detector_id=self.detector_id,
                            affected_contract=c_name,
                            affected_function=f_name,
                            preconditions=["Victim authorized account is tricked into interacting with an attacker intermediary contract"],
                            exploitability=0.8,
                            economic_impact="high",
                            remediation_guidance="Use 'msg.sender' instead of 'tx.origin'."
                        ))

        return findings

@DetectorRegistry.register
class UnprotectedInitializerDetector(BaseDetector):
    detector_id = "unprotected_initializer"
    name = "Unprotected Contract Initialization Function"
    category = "access_control"
    default_severity = "critical"
    default_confidence = 0.9
    positive_fixture = "VulnerableAccessControl.sol"
    negative_fixture = "SecureAccessControl.sol"
    description = "An initialization function (e.g. initialize()) in a proxy or upgradeable contract lacks the 'initializer' modifier or reentrancy protection."
    recommendation = "Use OpenZeppelin's 'Initializable' contract and guard with the 'initializer' modifier."

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                for f_name, func in contract.functions.items():
                    if f_name.lower() in {"initialize", "init"} and func.visibility in {"public", "external"}:
                        has_initializer = any("initializ" in m.lower() for m in func.modifiers)
                        has_init_guard = bool(re.search(r'\binitialized\b|\binit\b', func.body_source.lower()))

                        if not has_initializer and not has_init_guard:
                            line = func.location.line_start if func.location else 1
                            findings.append(SecurityFinding(
                                id=f"unprotected_init_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                                title=f"Unprotected Initializer in {c_name}.{f_name}()",
                                category=self.category,
                                severity="critical",
                                confidence=self.default_confidence,
                                description=f"Initialization function '{f_name}' can be invoked repeatedly by anyone to reassign contract state and ownership.",
                                recommendation=self.recommendation,
                                evidence=FindingEvidence(
                                    file_path=unit.file_path,
                                    line_start=line,
                                    line_end=line,
                                    statement=f"function {f_name}() {func.visibility}",
                                    detector_provenance=self.detector_id
                                ),
                                detector_id=self.detector_id,
                                affected_contract=c_name,
                                affected_function=f_name,
                                preconditions=["Attacker invokes initialize() after contract deployment"],
                                exploitability=0.95,
                                economic_impact="critical",
                                remediation_guidance="Inherit OpenZeppelin Initializable and attach the 'initializer' modifier."
                            ))

        return findings
