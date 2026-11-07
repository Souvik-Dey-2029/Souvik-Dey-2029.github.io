from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel

class FindingResponse(BaseModel):
    """
    Schema for security finding item.
    """
    id: str
    analysis_id: str
    title: str
    vulnerability_type: str
    severity: str
    description: str
    file_path: str
    line_number: Optional[int] = None
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    verification_status: str
    attack_preconditions: Optional[str] = None
    remediation_guidance: Optional[str] = None
    historical_reference: Optional[str] = None
    detector_id: Optional[str] = None
    analyzer: Optional[str] = "Slither"
    affected_contract: Optional[str] = None
    affected_function: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}

class AffectedCode(BaseModel):
    """
    Code snippet highlighting the vulnerability location.
    """
    file_path: str
    start_line: int
    end_line: int
    code_snippet: str

class PreconditionEvaluationItem(BaseModel):
    description: str
    status: str  # 'verified', 'missing', 'unknown'
    evidence_type: str = "DIRECT_SOURCE_EVIDENCE"  # 'DIRECT_SOURCE_EVIDENCE', 'HEURISTIC_INDICATION', 'UNKNOWN_CONDITION'
    evidence: Optional[str] = None

class HistoricalEvidenceItem(BaseModel):
    """
    Historical exploit reference evidence grounded in the curated corpus.
    """
    incident_id: str
    incident_name: str
    vulnerability_category: str
    match_strength: str  # 'STRONG', 'WEAK', 'IRRELEVANT'
    similarity_score: float
    root_cause: str
    attack_mechanism: str
    why_it_matches: str
    preconditions: List[PreconditionEvaluationItem] = []
    summary: str
    mitigation: str
    evidence_urls: List[str] = []

class TestExecutionInfo(BaseModel):
    """
    Status of test harness replay for verification.
    """
    test_framework: str
    test_status: str
    exploit_harness_available: bool

class RemediationPlan(BaseModel):
    """
    Remediation diff and mitigation strategy.
    """
    suggested_diff: Optional[str] = None
    summary: str

class InvestigationResponse(BaseModel):
    """
    Complete audit investigation report.
    """
    finding: FindingResponse
    affected_code: Optional[AffectedCode] = None
    explanation: str
    historical_evidence: List[HistoricalEvidenceItem] = []
    has_relevant_incident: bool = True
    attack_preconditions: List[str] = []
    related_patterns: List[str] = []
    test_execution: TestExecutionInfo
    remediation: RemediationPlan
