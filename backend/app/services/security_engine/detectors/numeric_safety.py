"""
Arithmetic & Numeric Safety Detectors (Family C)
Detects division by zero, dangerous unchecked arithmetic blocks, and precision loss.
"""

import re
import uuid
from typing import List, Dict, Any
from ..detector_registry import BaseDetector, DetectorRegistry, SecurityFinding, FindingEvidence

@DetectorRegistry.register
class DivisionByZeroDetector(BaseDetector):
    detector_id = "division_by_zero"
    name = "Unprotected Division By Zero Risk"
    category = "numeric_safety"
    default_severity = "medium"
    default_confidence = 0.85
    positive_fixture = "VulnerableNumeric.sol"
    negative_fixture = "SecureNumeric.sol"
    description = "Division operations where the denominator is unverified or user-controlled can trigger transaction reverts."
    recommendation = "Ensure the denominator is validated with 'require(denominator > 0)' before division."

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                for f_name, func in contract.functions.items():
                    # Match pattern / variable
                    div_matches = list(re.finditer(r'/\s*([A-Za-z0-9_]+)', func.body_source))
                    for m in div_matches:
                        denom = m.group(1).strip()
                        if denom.isdigit():
                            if denom == "0":
                                line = (func.location.line_start if func.location else 1) + func.body_source[:m.start()].count("\n")
                                findings.append(self._create_finding(unit.file_path, c_name, f_name, line, m.group(0), "Direct division by zero constant"))
                        else:
                            # Check if denom is checked via require(denom > 0)
                            has_check = bool(re.search(r'require\s*\(\s*' + re.escape(denom) + r'\s*(?:>|!=)\s*0', func.body_source))
                            if not has_check and denom in func.body_source:
                                line = (func.location.line_start if func.location else 1) + func.body_source[:m.start()].count("\n")
                                findings.append(self._create_finding(unit.file_path, c_name, f_name, line, m.group(0), f"Denominator '{denom}' is not validated prior to division"))

        return findings

    def _create_finding(self, file_path: str, c_name: str, f_name: str, line: int, stmt: str, desc: str) -> SecurityFinding:
        return SecurityFinding(
            id=f"div_zero_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
            title=f"Potential Division by Zero in {c_name}.{f_name}()",
            category=self.category,
            severity="medium",
            confidence=self.default_confidence,
            description=f"In function '{f_name}', division operation on line {line} lacks zero-denominator check: {desc}.",
            recommendation=self.recommendation,
            evidence=FindingEvidence(
                file_path=file_path,
                line_start=line,
                line_end=line,
                statement=stmt,
                detector_provenance=self.detector_id
            ),
            detector_id=self.detector_id,
            affected_contract=c_name,
            affected_function=f_name,
            preconditions=["Denominator evaluates to 0 during transaction execution"],
            exploitability=0.5,
            economic_impact="medium",
            remediation_guidance="Verify denominators with require(denom > 0, 'Zero denominator') before performing division."
        )

@DetectorRegistry.register
class PrecisionLossDetector(BaseDetector):
    detector_id = "precision_loss_division_before_multiplication"
    name = "Precision Loss from Division Before Multiplication"
    category = "numeric_safety"
    default_severity = "medium"
    default_confidence = 0.9
    positive_fixture = "VulnerableNumeric.sol"
    negative_fixture = "SecureNumeric.sol"
    description = "Performing integer division before multiplication leads to truncation and rounding down to zero."
    recommendation = "Reorder expressions to perform multiplication before division (e.g., (a * c) / b)."

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                for f_name, func in contract.functions.items():
                    # Match pattern: (a / b) * c or a / b * c
                    loss_matches = list(re.finditer(r'([A-Za-z0-9_]+)\s*/\s*([A-Za-z0-9_]+)\s*\*\s*([A-Za-z0-9_]+)', func.body_source))
                    for m in loss_matches:
                        line = (func.location.line_start if func.location else 1) + func.body_source[:m.start()].count("\n")
                        findings.append(SecurityFinding(
                            id=f"prec_loss_{c_name}_{f_name}_{uuid.uuid4().hex[:6]}",
                            title=f"Precision Loss in {c_name}.{f_name}()",
                            category=self.category,
                            severity="medium",
                            confidence=self.default_confidence,
                            description=f"Arithmetic expression '{m.group(0)}' on line {line} performs division prior to multiplication, truncating precision.",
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
                            preconditions=["Values where a < b cause intermediate result to round to 0"],
                            exploitability=0.6,
                            economic_impact="medium",
                            remediation_guidance="Multiply first, then divide: e.g. (a * c) / b."
                        ))

        return findings
