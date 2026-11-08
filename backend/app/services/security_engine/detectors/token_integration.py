"""
Token Integration Detectors (Family H)
Detects unchecked ERC20 return values and unsafe token transfer patterns.
"""

import re
import uuid
from typing import List, Dict, Any
from ..detector_registry import BaseDetector, DetectorRegistry, SecurityFinding, FindingEvidence

@DetectorRegistry.register
class UncheckedERC20TransferDetector(BaseDetector):
    detector_id = "unchecked_erc20_transfer"
    name = "Unchecked ERC20 Return Value / Missing SafeERC20"
    category = "token"
    default_severity = "medium"
    default_confidence = 0.92
    positive_fixture = "VulnerableDeFiToken.sol"
    negative_fixture = "SecureDeFiToken.sol"
    description = "Some ERC20 tokens (e.g. USDT) do not return a boolean on transfer/transferFrom, or return false on failure without reverting."
    recommendation = "Use OpenZeppelin's SafeERC20 library methods (safeTransfer, safeTransferFrom)."

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                for f_name, func in contract.functions.items():
                    # Look for token.transfer or token.transferFrom without SafeERC20 or require
                    lines = func.body_source.splitlines()
                    for idx, line in enumerate(lines):
                        clean = line.strip()
                        # Unchecked transfer pattern: e.g. token.transfer(to, amount); without require( or safeTransfer
                        if re.search(r'^[A-Za-z0-9_]+\.(transfer|transferFrom)\s*\(', clean) and not clean.startswith("require") and not "safe" in clean.lower():
                            line_no = (func.location.line_start if func.location else 1) + idx
                            findings.append(SecurityFinding(
                                id=f"unchecked_erc20_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                                title=f"Unchecked ERC20 Return in {c_name}.{f_name}()",
                                category=self.category,
                                severity="medium",
                                confidence=self.default_confidence,
                                description=f"Line {line_no} invokes ERC20 transfer/transferFrom without verifying return status or using SafeERC20.",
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
                                preconditions=["Token reverts or returns false on failed transfer"],
                                exploitability=0.7,
                                economic_impact="medium",
                                remediation_guidance="Import OpenZeppelin SafeERC20 and use token.safeTransfer(to, amount)."
                            ))

        return findings
