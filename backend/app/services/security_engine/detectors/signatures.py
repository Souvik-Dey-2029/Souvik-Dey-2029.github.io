"""
Cryptography & Signature Security Detectors (Family I)
Detects signature replay risks and unchecked ecrecover return values.
"""

import re
import uuid
from typing import List, Dict, Any
from ..detector_registry import BaseDetector, DetectorRegistry, SecurityFinding, FindingEvidence

@DetectorRegistry.register
class SignatureReplayDetector(BaseDetector):
    detector_id = "signature_replay_missing_nonce"
    name = "Signature Replay / Missing Nonce Tracking"
    category = "cryptography"
    default_severity = "high"
    default_confidence = 0.9
    positive_fixture = "VulnerableSignature.sol"
    negative_fixture = "SecureSignature.sol"
    description = "Off-chain signatures verified without per-user nonces or tracking consumed hashes can be replayed repeatedly."
    recommendation = "Include a sequential nonce or mark message hash as executed (e.g. executed[hash] = true)."

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                for f_name, func in contract.functions.items():
                    # Check for ecrecover or ECDSA.recover
                    if "ecrecover" in func.body_source.lower() or "recover(" in func.body_source.lower():
                        # Check if nonces or executed mapping exists
                        has_nonce = bool(re.search(r'\b(nonce|nonces|executed|usedsignatures|usedhashes)\b', func.body_source.lower()))
                        if not has_nonce:
                            line = func.location.line_start if func.location else 1
                            findings.append(SecurityFinding(
                                id=f"sig_replay_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                                title=f"Signature Replay Risk in {c_name}.{f_name}()",
                                category=self.category,
                                severity="high",
                                confidence=self.default_confidence,
                                description=f"Function '{f_name}' on line {line} verifies cryptographic signatures without tracking a consumed nonce or hash flag.",
                                recommendation=self.recommendation,
                                evidence=FindingEvidence(
                                    file_path=unit.file_path,
                                    line_start=line,
                                    line_end=line,
                                    statement="ecrecover without nonce check",
                                    detector_provenance=self.detector_id
                                ),
                                detector_id=self.detector_id,
                                affected_contract=c_name,
                                affected_function=f_name,
                                preconditions=["Attacker re-submits a previously valid signature"],
                                exploitability=0.85,
                                economic_impact="high",
                                remediation_guidance="Incorporate nonces mapping (nonces[signer]++) and domain separator."
                            ))

        return findings

@DetectorRegistry.register
class UncheckedECRecoverDetector(BaseDetector):
    detector_id = "unchecked_ecrecover_zero"
    name = "Missing ecrecover Zero-Address Check"
    category = "cryptography"
    default_severity = "high"
    default_confidence = 0.95
    positive_fixture = "VulnerableSignature.sol"
    negative_fixture = "SecureSignature.sol"
    description = "Solidity ecrecover returns address(0) on invalid signature inputs. If compared against uninitialized state, authorization succeeds."
    recommendation = "Always verify: require(signer != address(0), 'Invalid signature'); or use OpenZeppelin ECDSA library."

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                for f_name, func in contract.functions.items():
                    if "ecrecover(" in func.body_source:
                        has_zero_check = bool(re.search(r'!= address\(0\)|> address\(0\)', func.body_source))
                        if not has_zero_check:
                            match = re.search(r'ecrecover\(', func.body_source)
                            line = (func.location.line_start if func.location else 1) + func.body_source[:match.start()].count("\n")
                            findings.append(SecurityFinding(
                                id=f"ecrecover_zero_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                                title=f"Missing ecrecover Zero-Address Check in {c_name}.{f_name}()",
                                category=self.category,
                                severity="high",
                                confidence=self.default_confidence,
                                description=f"ecrecover result on line {line} is not checked against address(0). An invalid signature will evaluate to address(0).",
                                recommendation=self.recommendation,
                                evidence=FindingEvidence(
                                    file_path=unit.file_path,
                                    line_start=line,
                                    line_end=line,
                                    statement="ecrecover() without address(0) check",
                                    detector_provenance=self.detector_id
                                ),
                                detector_id=self.detector_id,
                                affected_contract=c_name,
                                affected_function=f_name,
                                preconditions=["Attacker supplies malformed signature causing ecrecover to return address(0)"],
                                exploitability=0.8,
                                economic_impact="high",
                                remediation_guidance="Use OpenZeppelin's ECDSA.recover() or check require(signer != address(0))."
                            ))

        return findings
