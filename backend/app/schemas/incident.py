from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel

class IncidentResponse(BaseModel):
    id: str
    incident_id: str
    name: str
    vulnerability_category: str
    root_cause: str
    affected_protocols: Optional[str] = None
    loss_amount_usd: Optional[str] = None
    attack_sequence: Optional[List[str]] = None
    required_preconditions: Optional[List[str]] = None
    vulnerable_code_snippet: Optional[str] = None
    fixed_code_snippet: Optional[str] = None
    mitigation: str
    test_harness_template: Optional[str] = None
    evidence_urls: Optional[List[str]] = None
    verification_status: str
    created_at: datetime

    model_config = {"from_attributes": True}

class IncidentRetrieveRequest(BaseModel):
    query: str
    vulnerability_category: Optional[str] = None
    limit: int = 5

class PreconditionStatusItem(BaseModel):
    description: str
    status: str  # 'verified', 'missing', 'unknown'
    evidence_type: str = "DIRECT_SOURCE_EVIDENCE"  # 'DIRECT_SOURCE_EVIDENCE', 'HEURISTIC_INDICATION', 'UNKNOWN_CONDITION'
    evidence: Optional[str] = None

class IncidentMatchItem(BaseModel):
    incident: IncidentResponse
    match_strength: str  # 'STRONG', 'WEAK', 'IRRELEVANT'
    relevance_score: float  # Deterministically calculated via documented algorithm
    attack_mechanism: str
    why_it_matches: str
    precondition_evaluation: List[PreconditionStatusItem] = []
    matched_preconditions: List[str] = []
    applicable_mechanisms: List[str] = []
    explanation: str

class IncidentRetrieveResponse(BaseModel):
    matches: List[IncidentMatchItem]
    total_evaluated: int
    has_relevant_matches: bool = True
