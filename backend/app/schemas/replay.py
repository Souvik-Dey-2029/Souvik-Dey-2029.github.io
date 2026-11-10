from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class ReplayExecuteRequest(BaseModel):
    finding_id: str
    incident_id: Optional[str] = None
    custom_harness: Optional[str] = None


class ReplayCreateRequest(BaseModel):
    finding_id: Optional[str] = None
    contract_id: Optional[str] = None
    project_id: Optional[str] = None
    incident_id: Optional[str] = None
    custom_harness: Optional[str] = None
    compiler_version: Optional[str] = "0.8.20"


class ReplayResponse(BaseModel):
    id: str
    finding_id: str
    incident_id: Optional[str] = None
    test_framework: str
    status: str
    result_state: str  # REPRODUCED, NOT_REPRODUCED, TEST_EXECUTION_FAILED, INCONCLUSIVE
    execution_trace: Optional[str] = None
    gas_used: Optional[int] = None
    duration_ms: Optional[int] = None
    stdout: Optional[str] = None
    stderr: Optional[str] = None
    error_message: Optional[str] = None
    executed_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ReplayStatusResponse(BaseModel):
    id: str
    status: str  # queued, running, completed, failed, cancelled
    stage: str   # initializing, compiling, booting_evm, deploying, executing_test, analyzing_traces, completed
    progress_percent: int = Field(default=0, ge=0, le=100)
    result_state: Optional[str] = None  # REPRODUCED, NOT_REPRODUCED, TEST_EXECUTION_FAILED, INCONCLUSIVE
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class ReplayTraceResponse(BaseModel):
    id: str
    execution_trace: Optional[str] = None
    structured_traces: List[Dict[str, Any]] = Field(default_factory=list)
    raw_stdout: Optional[str] = None
    raw_stderr: Optional[str] = None


class ReplayReportResponse(BaseModel):
    id: str
    project_id: Optional[str] = None
    contract_name: Optional[str] = None
    result_state: str
    verdict_badge: str
    duration_ms: Optional[int] = None
    report: Dict[str, Any] = Field(default_factory=dict)
    markdown_report: str = ""


class ReplayDetailsResponse(BaseModel):
    id: str
    finding_id: Optional[str] = None
    incident_id: Optional[str] = None
    project_id: Optional[str] = None
    contract_id: Optional[str] = None
    contract_name: Optional[str] = None
    test_framework: str = "foundry"
    status: str
    stage: str = "completed"
    progress_percent: int = 100
    result_state: str
    verdict_badge: Optional[str] = None
    deployed_contract_address: Optional[str] = None
    deployment_transaction_hash: Optional[str] = None
    gas_used: Optional[int] = None
    duration_ms: Optional[int] = None
    execution_trace: Optional[str] = None
    structured_traces: List[Dict[str, Any]] = Field(default_factory=list)
    stdout: Optional[str] = None
    stderr: Optional[str] = None
    error_message: Optional[str] = None
    report: Optional[Dict[str, Any]] = None
    markdown_report: Optional[str] = None
    executed_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ReplayListItemResponse(BaseModel):
    id: str
    finding_id: Optional[str] = None
    finding_title: Optional[str] = None
    vulnerability_type: Optional[str] = None
    severity: Optional[str] = None
    project_id: Optional[str] = None
    contract_name: Optional[str] = None
    status: str
    stage: Optional[str] = "completed"
    progress_percent: int = 100
    result_state: str
    verdict_badge: Optional[str] = None
    gas_used: Optional[int] = None
    duration_ms: Optional[int] = None
    created_at: datetime
    executed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ReplayCancelResponse(BaseModel):
    id: str
    cancelled: bool
    message: str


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
    failure_kind: Optional[str] = None
    test_execution: Optional[ReplayResponse] = None
    created_at: datetime

    model_config = {"from_attributes": True}
