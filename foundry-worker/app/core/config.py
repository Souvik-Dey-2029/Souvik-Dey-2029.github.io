import os
import shutil
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

class WorkerSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    WORKER_ENV: str = "production"
    WORKER_HOST: str = "0.0.0.0"
    WORKER_PORT: int = 8001
    
    # Authentication
    FOUNDRY_WORKER_API_KEY: str = "exploitreplay-dev-worker-key"
    
    # Limits & Sandboxing
    MAX_EXECUTION_TIMEOUT_SECONDS: int = 60
    DEFAULT_EXECUTION_TIMEOUT_SECONDS: int = 30
    MAX_SOURCE_CODE_BYTES: int = 524288  # 512 KB
    MAX_CONCURRENT_WORKSPACES: int = 10
    
    # Binary overrides (optional)
    FORGE_BIN_PATH: Optional[str] = None
    ANVIL_BIN_PATH: Optional[str] = None
    SOLC_BIN_PATH: Optional[str] = None

settings = WorkerSettings()

def resolve_binary(bin_name: str, config_override: Optional[str] = None) -> Optional[str]:
    """Resolves executable path checking config override, PATH, and standard directories."""
    if config_override and os.path.exists(config_override):
        return os.path.abspath(config_override)

    system_path = shutil.which(bin_name)
    if system_path:
        return system_path

    # Check ~/.foundry/bin
    foundry_bin = os.path.expanduser(
        f"~/.foundry/bin/{bin_name}.exe" if os.name == "nt" else f"~/.foundry/bin/{bin_name}"
    )
    if os.path.exists(foundry_bin):
        return foundry_bin

    # Check Windows/Linux system install locations
    if os.name == "nt":
        local_app = os.path.expandvars(f"%LOCALAPPDATA%\\Foundry\\bin\\{bin_name}.exe")
        if os.path.exists(local_app):
            return local_app

    return None
