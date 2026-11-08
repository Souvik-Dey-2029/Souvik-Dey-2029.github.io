"""
DeFi & Financial Logic Detectors (Family G)
Detects missing slippage protection, fee-on-transfer accounting errors, and decimal assumptions.
"""

import re
import uuid
from typing import List, Dict, Any
from ..detector_registry import BaseDetector, DetectorRegistry, SecurityFinding, FindingEvidence

@DetectorRegistry.register
class MissingSlippageProtectionDetector(BaseDetector):
    detector_id = "missing_slippage_protection"
    name = "Missing Slippage Protection in Swap / Liquidity Operation"
    category = "defi"
    default_severity = "high"
    default_confidence = 0.9
    positive_fixture = "VulnerableDeFiToken.sol"
    negative_fixture = "SecureDeFiToken.sol"
    description = "Executing swaps or liquidity operations with minAmountOut = 0 or no deadline enables sandwich attacks by MEV searchers."
    recommendation = "Provide non-zero minAmountOut derived from user tolerance and enforce a strict transaction deadline."

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                for f_name, func in contract.functions.items():
                    # Check for swap calls with literal 0 for minAmount
                    swap_match = re.search(r'\b(swapExactTokensForTokens|swapTokensForExactTokens|swapExactETHForTokens)\s*\([^,]+,\s*0\s*,', func.body_source)
                    if swap_match:
                        line = (func.location.line_start if func.location else 1) + func.body_source[:swap_match.start()].count("\n")
                        findings.append(SecurityFinding(
                            id=f"slippage_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                            title=f"Zero Slippage Protection in {c_name}.{f_name}()",
                            category=self.category,
                            severity="high",
                            confidence=self.default_confidence,
                            description=f"Function '{f_name}' on line {line} specifies '0' for amountOutMin, leaving transactions open to sandwich attacks and full slippage loss.",
                            recommendation=self.recommendation,
                            evidence=FindingEvidence(
                                file_path=unit.file_path,
                                line_start=line,
                                line_end=line,
                                statement=swap_match.group(0),
                                detector_provenance=self.detector_id
                            ),
                            detector_id=self.detector_id,
                            affected_contract=c_name,
                            affected_function=f_name,
                            preconditions=["MEV bot intercepts transaction in public mempool and executes frontrun/backrun swap"],
                            exploitability=0.9,
                            economic_impact="high",
                            remediation_guidance="Pass a validated 'minAmountOut' parameter specified by the caller."
                        ))

        return findings

@DetectorRegistry.register
class FeeOnTransferAccountingDetector(BaseDetector):
    detector_id = "fee_on_transfer_accounting"
    name = "Fee-On-Transfer Token Incompatibility"
    category = "defi"
    default_severity = "medium"
    default_confidence = 0.85
    positive_fixture = "VulnerableDeFiToken.sol"
    negative_fixture = "SecureDeFiToken.sol"
    description = "Assuming the received token amount exactly matches the transferred amount breaks with deflationary or fee-on-transfer tokens."
    recommendation = "Measure actual received balance: uint256 received = token.balanceOf(address(this)) - balanceBefore;"

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                for f_name, func in contract.functions.items():
                    # Check transferFrom followed directly by balances[msg.sender] += amount without checking actual balance diff
                    if "transferfrom" in func.body_source.lower() and "+= amount" in func.body_source.lower():
                        has_diff_check = bool(re.search(r'balanceof\s*\([^)]*\)\s*-\s*balancebefore', func.body_source.lower()))
                        if not has_diff_check:
                            match = re.search(r'transferfrom', func.body_source, re.IGNORECASE)
                            line = (func.location.line_start if func.location else 1) + func.body_source[:match.start()].count("\n")
                            findings.append(SecurityFinding(
                                id=f"fee_on_transfer_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                                title=f"Fee-on-Transfer Accounting Risk in {c_name}.{f_name}()",
                                category=self.category,
                                severity="medium",
                                confidence=self.default_confidence,
                                description=f"Function '{f_name}' credits full deposit amount on line {line} without verifying actual balance received after token fees.",
                                recommendation=self.recommendation,
                                evidence=FindingEvidence(
                                    file_path=unit.file_path,
                                    line_start=line,
                                    line_end=line,
                                    statement="transferFrom without balance difference check",
                                    detector_provenance=self.detector_id
                                ),
                                detector_id=self.detector_id,
                                affected_contract=c_name,
                                affected_function=f_name,
                                preconditions=["User deposits a fee-on-transfer or rebasing token"],
                                exploitability=0.6,
                                economic_impact="medium",
                                remediation_guidance="Calculate actual received amount via balanceOf(address(this)) difference."
                            ))

        return findings
