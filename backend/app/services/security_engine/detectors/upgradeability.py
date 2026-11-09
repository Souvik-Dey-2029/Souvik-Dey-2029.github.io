"""
Upgradeability & Storage Layout Detectors (Family J)
Detects missing storage gaps in upgradeable base contracts.
"""

import re
import uuid
from typing import List, Dict, Any
from ..detector_registry import BaseDetector, DetectorRegistry, SecurityFinding, FindingEvidence

@DetectorRegistry.register
class MissingStorageGapDetector(BaseDetector):
    detector_id = "missing_storage_gap"
    name = "Missing Storage Gap in Upgradeable Base Contract"
    category = "upgradeability"
    default_severity = "low"
    default_confidence = 0.85
    positive_fixture = "VulnerableProxy.sol"
    negative_fixture = "SecureProxy.sol"
    description = "Upgradeable contracts intended for inheritance must define a storage gap (__gap) to prevent storage layout collisions in future upgrades."
    recommendation = "Declare uint256[50] private __gap; at the bottom of upgradeable base contracts."

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []

        for unit in compilation_units.values():
            for c_name, contract in unit.contracts.items():
                is_upgradeable = any("upgradeable" in p.lower() or "initializ" in p.lower() for p in contract.inherits)
                if is_upgradeable and contract.kind == "contract" and not c_name.lower().endswith("initializable"):
                    has_gap = any("__gap" in v.name.lower() for v in contract.state_variables.values())
                    if not has_gap:
                        line = contract.location.line_start if contract.location else 1
                        findings.append(SecurityFinding(
                            id=f"storage_gap_{c_name}_{uuid.uuid4().hex[:6]}",
                            title=f"Missing Storage Gap in {c_name}",
                            category=self.category,
                            severity="low",
                            confidence=self.default_confidence,
                            description=f"Upgradeable contract '{c_name}' does not declare a storage gap reserved array (__gap). Adding state in revisions will corrupt sub-contract storage.",
                            recommendation=self.recommendation,
                            evidence=FindingEvidence(
                                file_path=unit.file_path,
                                line_start=line,
                                line_end=line,
                                statement=f"contract {c_name}",
                                detector_provenance=self.detector_id
                            ),
                            detector_id=self.detector_id,
                            affected_contract=c_name,
                            affected_function=None,
                            preconditions=["Future contract upgrade adds new state variables"],
                            exploitability=0.3,
                            economic_impact="medium",
                            remediation_guidance="Add: uint256[50] private __gap; to reserve storage slots."
                        ))

        return findings
