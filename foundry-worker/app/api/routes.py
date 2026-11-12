import subprocess
from typing import Optional
from fastapi import APIRouter, Depends, status
from app.api.deps import verify_api_key
from app.api.schemas import (
    HealthResponse,
    ExecuteReplayRequest,
    ExecuteReplayResponse,
    ExecutePatchVerifyRequest,
    ExecutePatchVerifyResponse,
)
from app.core.config import settings, resolve_binary
from app.core.sandbox import get_active_workspaces_count
from app.services.replay_executor import execute_replay
from app.services.patch_executor import execute_patch_verification

router = APIRouter()

def _get_bin_version(bin_path: Optional[str]) -> Optional[str]:
    if not bin_path:
        return None
    try:
        res = subprocess.run([bin_path, "--version"], capture_output=True, text=True, timeout=3.0)
        if res.returncode == 0:
            return res.stdout.strip().splitlines()[0]
    except Exception:
        pass
    return None

@router.get("/health", response_model=HealthResponse, tags=["Health"])
def health_check() -> HealthResponse:
    forge_bin = resolve_binary("forge", settings.FORGE_BIN_PATH)
    anvil_bin = resolve_binary("anvil", settings.ANVIL_BIN_PATH)

    forge_avail = bool(forge_bin)
    anvil_avail = bool(anvil_bin)
    status_str = "healthy" if (forge_avail and anvil_avail) else "degraded"

    return HealthResponse(
        status=status_str,
        version="1.0.0",
        forge_available=forge_avail,
        anvil_available=anvil_avail,
        forge_version=_get_bin_version(forge_bin),
        anvil_version=_get_bin_version(anvil_bin),
        active_workspaces=get_active_workspaces_count(),
    )

@router.post(
    "/api/v1/execute-replay",
    response_model=ExecuteReplayResponse,
    status_code=status.HTTP_200_OK,
    tags=["Execution"],
)
async def api_execute_replay(
    payload: ExecuteReplayRequest,
    _token: str = Depends(verify_api_key),
) -> ExecuteReplayResponse:
    timeout_sec = min(payload.timeout_seconds, settings.MAX_EXECUTION_TIMEOUT_SECONDS)
    result = await execute_replay(
        contract_source=payload.contract_source,
        vulnerability_type=payload.vulnerability_type,
        contract_name=payload.contract_name,
        custom_harness=payload.custom_harness,
        compiler_version=payload.compiler_version,
        timeout_seconds=timeout_sec,
    )
    return ExecuteReplayResponse(**result)

@router.post(
    "/api/v1/execute-patch-verify",
    response_model=ExecutePatchVerifyResponse,
    status_code=status.HTTP_200_OK,
    tags=["Execution"],
)
async def api_execute_patch_verify(
    payload: ExecutePatchVerifyRequest,
    _token: str = Depends(verify_api_key),
) -> ExecutePatchVerifyResponse:
    timeout_sec = min(payload.timeout_seconds, settings.MAX_EXECUTION_TIMEOUT_SECONDS)
    result = await execute_patch_verification(
        vulnerable_source=payload.vulnerable_source,
        patched_source=payload.patched_source,
        vulnerability_type=payload.vulnerability_type,
        contract_name=payload.contract_name,
        compiler_version=payload.compiler_version,
        timeout_seconds=timeout_sec,
    )
    return ExecutePatchVerifyResponse(**result)

