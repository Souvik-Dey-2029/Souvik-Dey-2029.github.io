from typing import Optional
from pydantic import BaseModel

class HealthResponse(BaseModel):
    """
    Schema for health check response.
    """
    status: str
    version: str
    environment: str
    database: str

class MessageResponse(BaseModel):
    """
    Generic message response for simple actions.
    """
    message: str
    success: bool = True

