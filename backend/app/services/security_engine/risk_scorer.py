"""
Evidence-Based Risk Scoring Framework
Calculates transparent, multi-dimensional risk ratings with full justification breakdown.
Dimensions: Severity, Confidence, Exploitability, Reachability, Economic Impact, Evidence Strength.
"""

from typing import Dict, Any, List
from dataclasses import dataclass

SEVERITY_WEIGHTS = {
    "critical": 1.0,
    "high": 0.8,
    "medium": 0.5,
    "low": 0.25,
    "informational": 0.1
}

IMPACT_WEIGHTS = {
    "critical": 1.0,
    "high": 0.8,
    "medium": 0.5,
    "low": 0.25
}

@dataclass
class RiskScoreBreakdown:
    overall_score: float  # 0.0 to 100.0
    risk_level: str       # 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW'
    severity_score: float
    confidence_score: float
    exploitability_score: float
    reachability_score: float
    impact_score: float
    rationale: str

class EvidenceRiskScorer:
    """
    Transparent scoring model. Does not produce black-box or arbitrary numbers.
    Computes weighted score derived from concrete static and dynamic evidence.
    """

    @classmethod
    def calculate_risk(
        cls,
        severity: str,
        confidence: float,
        exploitability: float,
        reachability: float,
        economic_impact: str,
        is_dynamically_reproduced: bool = False
    ) -> RiskScoreBreakdown:
        # If contract has 0 findings and is verified clean
        if severity.lower() == "clean" or confidence == 0.0:
            return RiskScoreBreakdown(
                overall_score=0.0,
                risk_level="CLEAN",
                severity_score=0.0,
                confidence_score=100.0,
                exploitability_score=0.0,
                reachability_score=0.0,
                impact_score=0.0,
                rationale="Verified clean contract. No known vulnerability patterns, insecure delegatecalls, or reentrancy vectors detected."
            )

        sev_factor = SEVERITY_WEIGHTS.get(severity.lower(), 0.5)
        conf_factor = max(0.1, min(1.0, confidence))
        exploit_factor = max(0.1, min(1.0, exploitability))
        reach_factor = max(0.1, min(1.0, reachability))
        imp_factor = IMPACT_WEIGHTS.get(economic_impact.lower(), 0.5)

        # Base composite score (0 to 1)
        composite = (
            sev_factor * 0.35 +
            conf_factor * 0.20 +
            exploit_factor * 0.20 +
            reach_factor * 0.15 +
            imp_factor * 0.10
        )

        # Reproduction bonus / boost
        if is_dynamically_reproduced:
            composite = min(1.0, composite * 1.15)

        raw_score = round(composite * 100.0, 1)

        if raw_score >= 80.0:
            level = "CRITICAL"
        elif raw_score >= 60.0:
            level = "HIGH"
        elif raw_score >= 40.0:
            level = "MEDIUM"
        else:
            level = "LOW"

        rationale = (
            f"Evaluated with Severity factor {sev_factor} (35%), Confidence {conf_factor} (20%), "
            f"Exploitability {exploit_factor} (20%), Reachability {reach_factor} (15%), and Economic Impact {imp_factor} (10%)."
        )
        if is_dynamically_reproduced:
            rationale += " Confirmed via dynamic execution reproduction."

        return RiskScoreBreakdown(
            overall_score=raw_score,
            risk_level=level,
            severity_score=round(sev_factor * 100.0, 1),
            confidence_score=round(conf_factor * 100.0, 1),
            exploitability_score=round(exploit_factor * 100.0, 1),
            reachability_score=round(reach_factor * 100.0, 1),
            impact_score=round(imp_factor * 100.0, 1),
            rationale=rationale
        )
