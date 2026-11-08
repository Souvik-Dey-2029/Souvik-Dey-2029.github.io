"""
Solidity-Specific & Protocol-Level Detectors (Family K)
Detects weak block-variable randomness and missing zero-address input checks.
"""

import re
import uuid
from typing import List, Dict, Any
from ..detector_registry import BaseDetector, DetectorRegistry, SecurityFinding, FindingEvidence

@DetectorRegistry.register
class WeakRandomnessDetector(BaseDetector):
    detector_id = "weak_randomness"
    name = "Weak Randomness Using Block Variables"
    category = "solidity_specific"
    default_severity = "high"
    default_confidence = 0.95
    positive_fixture = "VulnerableProtocol.sol"
    negative_fixture = "SecureProtocol.sol"
    description = "Deriving pseudo-randomness from block.timestamp, blockhash, or block.prevrandao can be manipulated or predicted by block builders/validators."
    recommendation = "Use Chainlink VRF (Verifiable Random Function) or a commit-reveal scheme."

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                for f_name, func in contract.functions.items():
                    # Look for keccak256 with block.timestamp, block.difficulty, blockhash, block.prevrandao
                    rand_match = re.search(r'keccak256\s*\([^)]*(?:block\.timestamp|blockhash|block\.prevrandao|block\.difficulty)[^)]*\)', func.body_source)
                    if rand_match:
                        line = (func.location.line_start if func.location else 1) + func.body_source[:rand_match.start()].count("\n")
                        findings.append(SecurityFinding(
                            id=f"weak_rand_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                            title=f"Weak Block-Variable Randomness in {c_name}.{f_name}()",
                            category=self.category,
                            severity="high",
                            confidence=self.default_confidence,
                            description=f"Function '{f_name}' on line {line} computes pseudo-random values from miner/validator-controlled block variables.",
                            recommendation=self.recommendation,
                            evidence=FindingEvidence(
                                file_path=unit.file_path,
                                line_start=line,
                                line_end=line,
                                statement=rand_match.group(0),
                                detector_provenance=self.detector_id
                            ),
                            detector_id=self.detector_id,
                            affected_contract=c_name,
                            affected_function=f_name,
                            preconditions=["Attacker or block builder simulates block values before submitting transactions"],
                            exploitability=0.85,
                            economic_impact="high",
                            remediation_guidance="Integrate Chainlink VRF for cryptographic tamper-proof randomness."
                        ))

        return findings

@DetectorRegistry.register
class MissingZeroAddressValidationDetector(BaseDetector):
    detector_id = "missing_zero_address_validation"
    name = "Missing Zero-Address Validation on Critical Setter"
    category = "solidity_specific"
    default_severity = "low"
    default_confidence = 0.9
    positive_fixture = "VulnerableProtocol.sol"
    negative_fixture = "SecureProtocol.sol"
    description = "Setting critical contract addresses without verifying address != address(0) can result in permanently burned ownership or lost funds."
    recommendation = "Add a zero-address check: require(newAddress != address(0), 'Zero address');"

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                for f_name, func in contract.functions.items():
                    # Identify setters of address variables
                    if f_name.startswith("set") and func.visibility in {"public", "external"}:
                        addr_params = [p["name"] for p in func.parameters if "address" in p.get("type", "").lower() or "owner" in p["name"].lower() or "address" in p["name"].lower()]
                        if not addr_params:
                            # Check parameter names from signature
                            sig_matches = re.findall(r'address\s+([A-Za-z0-9_]+)', func.body_source + f"({f_name})")
                            addr_params = sig_matches

                        for param in addr_params:
                            has_zero_check = bool(re.search(r'require\s*\(\s*' + re.escape(param) + r'\s*!=\s*address\(0\)', func.body_source))
                            if not has_zero_check and param in func.body_source:
                                line = func.location.line_start if func.location else 1
                                findings.append(SecurityFinding(
                                    id=f"zero_addr_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                                    title=f"Missing Zero-Address Validation in {c_name}.{f_name}()",
                                    category=self.category,
                                    severity="low",
                                    confidence=self.default_confidence,
                                    description=f"Function '{f_name}' on line {line} assigns critical address '{param}' without verifying that it is non-zero.",
                                    recommendation=self.recommendation,
                                    evidence=FindingEvidence(
                                        file_path=unit.file_path,
                                        line_start=line,
                                        line_end=line,
                                        statement=f"function {f_name}(..., {param}, ...)",
                                        detector_provenance=self.detector_id
                                    ),
                                    detector_id=self.detector_id,
                                    affected_contract=c_name,
                                    affected_function=f_name,
                                    preconditions=["Accidental configuration error or zero-address parameter passed by admin"],
                                    exploitability=0.4,
                                    economic_impact="medium",
                                    remediation_guidance="Add: require(param != address(0), 'Invalid address');"
                                ))

        return findings
