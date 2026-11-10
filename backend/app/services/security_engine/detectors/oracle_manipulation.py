"""
Oracle & Price Manipulation Detectors (Family E)
Detects stale oracle data, missing roundId/updatedAt validation,
and vulnerable instant spot-price/reserve reliance.
"""

import re
import uuid
from typing import List, Dict, Any
from ..detector_registry import BaseDetector, DetectorRegistry, SecurityFinding, FindingEvidence

@DetectorRegistry.register
class StaleOracleDataDetector(BaseDetector):
    detector_id = "stale_oracle_data"
    name = "Missing Stale Oracle Data Validation"
    category = "oracle"
    default_severity = "high"
    default_confidence = 0.92
    positive_fixture = "VulnerableOracle.sol"
    negative_fixture = "SecureOracle.sol"
    description = "Chainlink latestRoundData() results must validate updatedAt > 0, block.timestamp - updatedAt <= staleness_threshold, and answeredInRound >= roundId."
    recommendation = "Validate returned timestamp: require(updatedAt > 0 && block.timestamp - updatedAt < MAX_DELAY, 'Stale price');"

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                for f_name, func in contract.functions.items():
                    if "latestrounddata" in func.body_source.lower():
                        # Check if updatedAt is validated
                        has_updated_check = bool(re.search(r'updatedat\s*(?:>|!=|<=|<)', func.body_source.lower()))
                        has_round_check = bool(re.search(r'answeredinround\s*(?:>=|==|>)', func.body_source.lower()))

                        if not has_updated_check or not has_round_check:
                            match = re.search(r'latestrounddata', func.body_source, re.IGNORECASE)
                            line = (func.location.line_start if func.location else 1) + func.body_source[:match.start()].count("\n")
                            findings.append(SecurityFinding(
                                id=f"stale_oracle_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                                title=f"Stale Price Feed in {c_name}.{f_name}()",
                                category=self.category,
                                severity="high",
                                confidence=self.default_confidence,
                                description=f"Oracle query in function '{f_name}' on line {line} consumes latestRoundData() without checking freshness (updatedAt) or answeredInRound.",
                                recommendation=self.recommendation,
                                evidence=FindingEvidence(
                                    file_path=unit.file_path,
                                    line_start=line,
                                    line_end=line,
                                    statement="latestRoundData()",
                                    detector_provenance=self.detector_id
                                ),
                                detector_id=self.detector_id,
                                affected_contract=c_name,
                                affected_function=f_name,
                                preconditions=["Chainlink node experiences delays, delivering stale prices during market volatility"],
                                exploitability=0.7,
                                economic_impact="critical",
                                remediation_guidance="Verify: require(updatedAt > 0 && answeredInRound >= roundId && block.timestamp - updatedAt < 3600, 'Stale price');"
                            ))

        return findings

@DetectorRegistry.register
class SpotPriceManipulationDetector(BaseDetector):
    detector_id = "spot_price_manipulation"
    name = "Vulnerable AMM Spot Price / Reserve Dependency"
    category = "oracle"
    default_severity = "critical"
    default_confidence = 0.9
    positive_fixture = "VulnerableOracle.sol"
    negative_fixture = "SecureOracle.sol"
    description = "Deriving asset valuations directly from current AMM reserves (getReserves()) or balance is vulnerable to flash-loan manipulation."
    recommendation = "Use a Time-Weighted Average Price (TWAP) or decentralized oracle (e.g. Chainlink) instead of instant AMM reserves."

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                for f_name, func in contract.functions.items():
                    # Check getReserves() followed by division or price calculation
                    if "getreserves" in func.body_source.lower() and ("price" in f_name.lower() or "price" in func.body_source.lower() or "value" in func.body_source.lower()):
                        match = re.search(r'getreserves', func.body_source, re.IGNORECASE)
                        line = (func.location.line_start if func.location else 1) + func.body_source[:match.start()].count("\n")
                        findings.append(SecurityFinding(
                            id=f"spot_price_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                            title=f"Flash-Loan Susceptible Spot Price in {c_name}.{f_name}()",
                            category=self.category,
                            severity="critical",
                            confidence=self.default_confidence,
                            description=f"Function '{f_name}' on line {line} calculates price directly from spot reserves. Attackers can distort reserves via flash loans.",
                            recommendation=self.recommendation,
                            evidence=FindingEvidence(
                                file_path=unit.file_path,
                                line_start=line,
                                line_end=line,
                                statement="getReserves()",
                                detector_provenance=self.detector_id
                            ),
                            detector_id=self.detector_id,
                            affected_contract=c_name,
                            affected_function=f_name,
                            preconditions=["Attacker executes flash loan swap before querying the vulnerable contract"],
                            exploitability=0.9,
                            economic_impact="critical",
                            remediation_guidance="Implement Uniswap v3 TWAP or Chainlink price feeds rather than instant reserve ratios."
                        ))

        return findings
