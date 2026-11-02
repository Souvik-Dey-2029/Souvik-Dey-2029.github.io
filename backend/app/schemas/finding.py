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
    verification_status: str
    attack_preconditions: Optional[str] = None
    remediation_guidance: Optional[str] = None
    historical_reference: Optional[str] = None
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

class HistoricalEvidenceItem(BaseModel):
    """
    Historical exploit reference evidence.
    """
    incident_name: str
    similarity_score: float
    summary: str
    mitigation: str

class TestExecutionInfo(BaseModel):
    """
    Status of test harness replay for verification.
    """
    test_framework: str
    test_status: str
    exploit_harness_available: bool

class RemediationPlan(BaseModel):
    """
    Remediation diff or actionable steps.
    """
    suggested_diff: Optional[str] = None
    summary: str

class InvestigationResponse(BaseModel):
    """
    Complete structured investigation data for a finding.
    """
    finding: FindingResponse
    affected_code: Optional[AffectedCode] = None
    explanation: str
    historical_evidence: List[HistoricalEvidenceItem] = []
    attack_preconditions: List[str] = []
    related_patterns: List[str] = []
    test_execution: TestExecutionInfo
    remediation: RemediationPlan
