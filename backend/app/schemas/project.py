from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field

class ProjectCreate(BaseModel):
    """
    Schema for creating a new project.
    """
    name: str = Field(..., min_length=1, max_length=255, description="Project name")
    description: Optional[str] = Field(None, max_length=2000, description="Optional project description")

class ProjectUpdate(BaseModel):
    """
    Schema for updating an existing project.
    """
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None

class ProjectResponse(BaseModel):
    """
    Schema for returning project information.
    """
    id: str
    user_id: str
    name: str
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    contract_count: int = 0
    analysis_count: int = 0

    model_config = {"from_attributes": True}
