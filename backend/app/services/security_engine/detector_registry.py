"""
Detector Registry & Standardized Vulnerability Detection Framework
Provides unified registration, categorization, metadata, evidence mapping,
and execution orchestration across all security analysis detectors.
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
import logging

logger = logging.getLogger("exploitreplay.security_engine.registry")

@dataclass
class FindingEvidence:
    file_path: str
    line_start: int
    line_end: int
    col_start: int = 1
    col_end: int = 1
    statement: str = ""
    detector_provenance: str = ""
    raw_snippet: Optional[str] = None

@dataclass
class SecurityFinding:
    id: str
    title: str
    category: str  # 'reentrancy', 'access_control', 'numeric_safety', 'external_calls', 'oracle', 'dos', 'defi', 'token', 'cryptography', 'upgradeability', 'solidity_specific'
    severity: str  # 'critical', 'high', 'medium', 'low', 'informational'
    confidence: float  # 0.0 to 1.0
    description: str
    recommendation: str
    evidence: FindingEvidence
    detector_id: str
    affected_contract: str
    affected_function: Optional[str] = None
    preconditions: List[str] = field(default_factory=list)
    exploitability: float = 0.5  # 0.0 to 1.0
    economic_impact: str = "medium"  # 'critical', 'high', 'medium', 'low'
    remediation_guidance: Optional[str] = None

class BaseDetector:
    """Base interface for all security detectors."""
    detector_id: str = "base_detector"
    name: str = "Base Detector"
    category: str = "general"
    default_severity: str = "medium"
    default_confidence: float = 0.8
    positive_fixture: str = ""
    negative_fixture: str = ""
    description: str = ""
    recommendation: str = ""

    def detect(self, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        raise NotImplementedError

class DetectorRegistry:
    """
    Central registry managing all registered security detectors.
    Maintains an explicit coverage matrix and executes detectors against compilation units.
    """
    _detectors: Dict[str, BaseDetector] = {}

    @classmethod
    def register(cls, detector_cls):
        inst = detector_cls()
        cls._detectors[inst.detector_id] = inst
        return detector_cls

    @classmethod
    def get_all_detectors(cls) -> List[BaseDetector]:
        return list(cls._detectors.values())

    @classmethod
    def get_detector(cls, detector_id: str) -> Optional[BaseDetector]:
        return cls._detectors.get(detector_id)

    @classmethod
    def get_coverage_matrix(cls) -> List[Dict[str, Any]]:
        return [
            {
                "detector_id": d.detector_id,
                "name": d.name,
                "category": d.category,
                "severity": d.default_severity,
                "confidence": d.default_confidence,
                "positive_fixture": d.positive_fixture,
                "negative_fixture": d.negative_fixture,
                "description": d.description
            }
            for d in cls._detectors.values()
        ]

    @classmethod
    def run_all(cls, compilation_units: Dict[str, Any], **kwargs) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []
        for det_id, det in cls._detectors.items():
            try:
                results = det.detect(compilation_units, **kwargs)
                findings.extend(results)
            except Exception as e:
                logger.error(f"Detector {det_id} execution error: {e}", exc_info=True)
        return findings
