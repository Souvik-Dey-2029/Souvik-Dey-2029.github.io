from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

class ContractCreate(BaseModel):
    """
    Schema for creating contract metadata.
    """
    project_id: str
    name: str
    compiler_version: str = "0.8.20"
    source_code: Optional[str] = None

class ContractResponse(BaseModel):
    """
    Schema for returning contract information.
    """
    id: str
    project_id: str
    name: str
    storage_path: str
    compiler_version: str
    source_code: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
