from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel

class ReplayExecuteRequest(BaseModel):
    finding_id: str
    incident_id: Optional[str] = None
    custom_harness: Optional[str] = None

class ReplayResponse(BaseModel):
    id: str
    finding_id: str
    incident_id: Optional[str] = None
    test_framework: str
    status: str
    result_state: str  # REPRODUCED, NOT_REPRODUCED, INCONCLUSIVE
    execution_trace: Optional[str] = None
    gas_used: Optional[int] = None
    duration_ms: Optional[int] = None
    stdout: Optional[str] = None
    stderr: Optional[str] = None
    error_message: Optional[str] = None
    executed_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}

class PatchVerificationRequest(BaseModel):
    finding_id: str
    patched_source_code: str
    incident_id: Optional[str] = None

class PatchVerificationResponse(BaseModel):
    id: str
    test_execution_id: str
    vulnerable_contract_id: str
    patched_contract_id: Optional[str] = None
    exploit_blocked: bool
    legitimate_flow_preserved: bool
    verification_verdict: str  # PATCH_VERIFIED, PATCH_FAILED, REGRESSION_DETECTED, INCONCLUSIVE
    summary: str
    failure_kind: Optional[str] = None  # identical_source, compilation_error, setup_failure, exploit_not_blocked, legitimate_functionality_broken, etc.
    test_execution: Optional[ReplayResponse] = None
    created_at: datetime

    model_config = {"from_attributes": True}

