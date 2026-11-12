import re
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field, field_validator

NAME_REGEX = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,64}$")
COMPILER_REGEX = re.compile(r"^v?0\.[4-8]\.\d+$")

class HealthResponse(BaseModel):
    status: str = Field(..., description="'healthy' or 'degraded'")
    version: str = "1.0.0"
    forge_available: bool
    anvil_available: bool
    forge_version: Optional[str] = None
    anvil_version: Optional[str] = None
    active_workspaces: int = 0


class ExecuteReplayRequest(BaseModel):
    contract_name: str = Field("TargetContract", max_length=64, description="Contract identifier")
    contract_source: str = Field(..., description="Solidity source code")
    vulnerability_type: str = Field("reentrancy", max_length=64, description="Target vulnerability class")
    custom_harness: Optional[str] = Field(None, description="Optional custom Forge test harness")
    compiler_version: str = Field("0.8.20", description="Target Solidity compiler version")
    timeout_seconds: int = Field(30, ge=1, le=120, description="Execution timeout in seconds")

    @field_validator("contract_name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        clean = v.replace(".sol", "").strip()
        if not NAME_REGEX.match(clean):
            raise ValueError(f"Invalid contract name '{clean}'. Must be alphanumeric with underscores.")
        return clean

    @field_validator("contract_source")
    @classmethod
    def validate_source(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Contract source code cannot be empty.")
        if len(v.encode("utf-8")) > 524288:
            raise ValueError("Contract source exceeds maximum size limit (512 KB).")
        return v

    @field_validator("compiler_version")
    @classmethod
    def validate_compiler(cls, v: str) -> str:
        clean = v.replace("v", "").strip()
        if not COMPILER_REGEX.match(clean):
            raise ValueError(f"Invalid compiler version '{v}'. Expected format like '0.8.20'.")
        return clean


class ExecuteReplayResponse(BaseModel):
    result_state: str = Field(..., description="'REPRODUCED', 'NOT_REPRODUCED', 'TEST_EXECUTION_FAILED', 'INCONCLUSIVE', or 'FAILED'")
    status: str = Field(..., description="'completed' or 'failed'")
    execution_trace: str = ""
    stdout: str = ""
    stderr: str = ""
    gas_used: Optional[int] = None
    duration_ms: int = 0
    error_message: Optional[str] = None
    failure_kind: Optional[str] = None


class ExecutePatchVerifyRequest(BaseModel):
    contract_name: str = Field("TargetContract", max_length=64)
    vulnerable_source: str = Field(..., description="Vulnerable baseline contract source")
    patched_source: str = Field(..., description="Patched remediation contract source")
    vulnerability_type: str = Field("reentrancy", max_length=64)
    compiler_version: str = Field("0.8.20")
    timeout_seconds: int = Field(30, ge=1, le=120)

    @field_validator("contract_name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        clean = v.replace(".sol", "").strip()
        if not NAME_REGEX.match(clean):
            raise ValueError(f"Invalid contract name '{clean}'. Must be alphanumeric with underscores.")
        return clean

    @field_validator("vulnerable_source", "patched_source")
    @classmethod
    def validate_source(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Source code cannot be empty.")
        if len(v.encode("utf-8")) > 524288:
            raise ValueError("Source code exceeds maximum size limit (512 KB).")
        return v

    @field_validator("compiler_version")
    @classmethod
    def validate_compiler(cls, v: str) -> str:
        clean = v.replace("v", "").strip()
        if not COMPILER_REGEX.match(clean):
            raise ValueError(f"Invalid compiler version '{v}'. Expected format like '0.8.20'.")
        return clean


class ExecutePatchVerifyResponse(BaseModel):
    verdict: str = Field(..., description="'PATCH_VERIFIED', 'PATCH_FAILED', 'REGRESSION_DETECTED', or 'INCONCLUSIVE'")
    exploit_blocked: bool
    legitimate_flow_preserved: bool
    summary: str
    vulnerable_run: Optional[Dict[str, Any]] = None
    patched_run: Optional[Dict[str, Any]] = None
    gas_used: Optional[int] = None
    duration_ms: int = 0
    error_message: Optional[str] = None
    failure_kind: Optional[str] = None

