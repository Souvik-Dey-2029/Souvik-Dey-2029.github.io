"""
Slither Findings Normalizer & Vulnerability Classification Service
Converts raw Slither JSON detector results into a normalized internal schema,
maps detector IDs to standard vulnerability categories, and extracts source mappings.
"""

import re
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

DETECTOR_CATEGORY_MAP: Dict[str, str] = {
    # Reentrancy
    "reentrancy-eth": "Reentrancy",
    "reentrancy-no-eth": "Reentrancy",
    "reentrancy-unlimited-gas": "Reentrancy",
    "reentrancy-benign": "Reentrancy",
    "reentrancy-events": "Reentrancy",
    
    # Access Control
    "suicidal": "Access Control",
    "tx-origin": "Access Control",
    "arbitrary-send-eth": "Access Control",
    "arbitrary-send-erc20": "Access Control",
    "arbitrary-send-erc20-permit": "Access Control",
    "protected-vars": "Access Control",
    "unprotected-upgrade": "Access Control",
    "controlled-delegatecall": "Access Control",

    # External Calls & Low-level interactions
    "unchecked-lowlevel": "External Calls",
    "unchecked-transfer": "External Calls",
    "unchecked-send": "External Calls",
    "calls-loop": "External Calls",
    "delegatecall-loop": "External Calls",
    "msg-value-loop": "External Calls",

    # Denial of Service
    "costly-loop": "Denial of Service",
    "dos-erc20": "Denial of Service",
    "assert-state": "Denial of Service",

    # Unchecked Return Values
    "unused-return": "Unchecked Return Values",

    # Arithmetic & Accounting
    "divide-before-multiply": "Arithmetic and Accounting",
    "tautology": "Arithmetic and Accounting",
    "boolean-cst": "Arithmetic and Accounting",

    # Incorrect State Management
    "uninitialized-state": "Incorrect State Management",
    "uninitialized-storage": "Incorrect State Management",
    "uninitialized-local": "Incorrect State Management",
    "shadowing-state": "Incorrect State Management",
    "shadowing-abstract": "Incorrect State Management",
    "write-after-write": "Incorrect State Management",

    # Best Practices / Informational
    "solc-version": "Solidity Best Practices",
    "naming-convention": "Solidity Best Practices",
    "const-candidate": "Solidity Best Practices",
    "external-function": "Solidity Best Practices",
    "pragma": "Solidity Best Practices",
    "dead-code": "Solidity Best Practices",
    "assembly": "Solidity Best Practices",
}

@dataclass
class NormalizedFinding:
    detector_id: str
    title: str
    description: str
    severity: str  # 'critical', 'high', 'medium', 'low', 'informational'
    confidence: str  # 'High', 'Medium', 'Low'
    vulnerability_category: str
    affected_contract: Optional[str] = None
    affected_function: Optional[str] = None
    file_path: str = "Contract.sol"
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    all_lines: List[int] = field(default_factory=list)
    source_mapping: Dict[str, Any] = field(default_factory=dict)
    recommendation: Optional[str] = None
    analyzer: str = "Slither"
    status: str = "STATIC_FINDING"
    raw_detector: Dict[str, Any] = field(default_factory=dict)

class SlitherFindingsNormalizer:
    """
    Normalizes structured Slither JSON output without fabricating findings.
    """

    @staticmethod
    def map_severity(impact: str, check_name: str) -> str:
        """
        Normalizes Slither impact strings to system severity levels.
        """
        norm_impact = (impact or "").strip().lower()
        
        # High impact reentrancy and suicidal access control mapped to critical
        if norm_impact == "high":
            if check_name in ("reentrancy-eth", "suicidal", "arbitrary-send-eth", "controlled-delegatecall"):
                return "critical"
            return "high"
        elif norm_impact == "medium":
            return "medium"
        elif norm_impact == "low":
            return "low"
        else:
            return "informational"

    @staticmethod
    def map_category(check_name: str) -> str:
        """
        Maps a Slither detector check string to a standard vulnerability category.
        """
        return DETECTOR_CATEGORY_MAP.get(check_name.lower(), "General Static Finding")

    def normalize_detector(self, det: Dict[str, Any], default_file_path: str = "Contract.sol") -> NormalizedFinding:
        """
        Parses a single Slither detector result dictionary.
        """
        check_name = det.get("check", "unknown-detector")
        impact = det.get("impact", "Informational")
        confidence = det.get("confidence", "Medium")
        description = det.get("description", "").strip()

        category = self.map_category(check_name)
        severity = self.map_severity(impact, check_name)

        # Extract elements and source mappings
        elements = det.get("elements", [])
        all_lines: List[int] = []
        node_lines: List[int] = []
        affected_contract: Optional[str] = None
        affected_function: Optional[str] = None
        resolved_file_path = default_file_path
        first_mapping: Dict[str, Any] = {}

        for el in elements:
            el_type = el.get("type", "")
            el_name = el.get("name", "")

            if el_type == "contract" and not affected_contract:
                affected_contract = el_name
            elif el_type == "function" and not affected_function:
                affected_function = el_name
            elif not affected_function and el.get("type_specific_fields"):
                parent = el.get("type_specific_fields", {}).get("parent", {})
                if parent.get("type") == "function" and parent.get("name"):
                    affected_function = parent.get("name")

            source_map = el.get("source_mapping", {})
            if source_map:
                if not first_mapping:
                    first_mapping = source_map

                filename_rel = source_map.get("filename_relative") or source_map.get("filename_short")
                if filename_rel and resolved_file_path == default_file_path:
                    resolved_file_path = filename_rel

                lines = source_map.get("lines", [])
                if lines:
                    all_lines.extend(lines)
                    if el_type in ("node", "expression", "variable", "statement"):
                        node_lines.extend(lines)

        dedup_lines = sorted(list(set(all_lines)))
        dedup_node_lines = sorted(list(set(node_lines)))
        line_start = dedup_node_lines[0] if dedup_node_lines else (dedup_lines[0] if dedup_lines else None)
        line_end = dedup_lines[-1] if len(dedup_lines) > 1 else line_start

        # Fallback to regex on description if affected_function still not extracted
        if not affected_function and description:
            m = re.search(r'\b[A-Za-z0-9_]+\.([A-Za-z0-9_]+)\(', description)
            if m:
                affected_function = m.group(1)
            elif "reentrancy" in check_name.lower():
                if re.search(r'\bwithdraw', description, re.IGNORECASE):
                    affected_function = "withdraw"

        # Build clean title
        title = f"Slither [{check_name}]: {category}"
        if affected_function:
            title = f"{category} in '{affected_function}' ({check_name})"

        recommendation = self._generate_recommendation(check_name, category)

        return NormalizedFinding(
            detector_id=check_name,
            title=title,
            description=description,
            severity=severity,
            confidence=confidence,
            vulnerability_category=category,
            affected_contract=affected_contract,
            affected_function=affected_function,
            file_path=resolved_file_path,
            line_start=line_start,
            line_end=line_end,
            all_lines=dedup_lines,
            source_mapping=first_mapping,
            recommendation=recommendation,
            analyzer="Slither",
            status="STATIC_FINDING",
            raw_detector=det
        )

    def normalize_json(self, slither_json: Dict[str, Any], default_file_path: str = "Contract.sol") -> List[NormalizedFinding]:
        """
        Normalizes all detectors in Slither JSON output.
        """
        detectors = slither_json.get("results", {}).get("detectors", [])
        normalized: List[NormalizedFinding] = []

        for det in detectors:
            finding = self.normalize_detector(det, default_file_path=default_file_path)
            normalized.append(finding)

        return normalized

    def _generate_recommendation(self, check_name: str, category: str) -> Optional[str]:
        """
        Provides remediation advice matching the official Slither recommendation for this check.
        """
        if category == "Reentrancy":
            return "Follow the Checks-Effects-Interactions (CEI) pattern: mutate state before calling external addresses. Use a reentrancy guard modifier (e.g. OpenZeppelin ReentrancyGuard)."
        elif check_name == "suicidal":
            return "Protect the selfdestruct function with an access control modifier (e.g. onlyOwner) or remove selfdestruct pursuant to EIP-6780."
        elif check_name == "tx-origin":
            return "Replace tx.origin with msg.sender for sender authorization to prevent phishing."
        elif category == "External Calls":
            return "Ensure return values of low-level calls or token transfers are checked, or use OpenZeppelin SafeERC20."
        elif category == "Access Control":
            return "Add appropriate access control modifiers (such as onlyOwner or AccessControl roles) to restrict caller authority."
        return None

slither_normalizer = SlitherFindingsNormalizer()
