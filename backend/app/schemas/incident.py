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

class IncidentMatchItem(BaseModel):
    incident: IncidentResponse
    relevance_score: float
    matched_preconditions: List[str] = []
    applicable_mechanisms: List[str] = []
    explanation: str

class IncidentRetrieveResponse(BaseModel):
    matches: List[IncidentMatchItem]
    total_evaluated: int

