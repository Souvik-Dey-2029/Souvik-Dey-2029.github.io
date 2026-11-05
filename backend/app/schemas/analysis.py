from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field

class AnalysisCreate(BaseModel):
    """
    Schema for initiating an analysis run.
    """
    project_id: str
    contract_id: str
    analysis_type: str = Field("quick", description="quick, deep, or historical_exploit_replay")

class JobStatusResponse(BaseModel):
    """
    Schema for background job status.
    """
    id: str
    status: str
    progress: int
    current_stage: str
    error_message: Optional[str] = None

class AnalysisResponse(BaseModel):
    """
    Schema for returning analysis details.
    """
    id: str
    project_id: str
    contract_id: str
    status: str
    analysis_type: str
    summary: Optional[str] = None
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    job: Optional[JobStatusResponse] = None

    model_config = {"from_attributes": True}

class AnalysisStatusResponse(BaseModel):
    """
    Schema for polling analysis progress.
    """
    analysis_id: str
    status: str
    progress: int
    current_stage: str
    findings_count: int = 0
    summary: Optional[str] = None
    error_message: Optional[str] = None
