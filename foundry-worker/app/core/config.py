import os
import shutil
from typing import Optional
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_DEV_KEYS = {
    "exploitreplay-dev-worker-key",
    "dev-secret",
    "secret",
    "change-me",
    "changeme",
}

class WorkerSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    WORKER_ENV: str = "production"
    WORKER_HOST: str = "0.0.0.0"
    WORKER_PORT: int = 8001
    PORT: Optional[int] = None
    
    # Authentication - default empty so production requires explicit configuration
    FOUNDRY_WORKER_API_KEY: str = ""
    
    # Limits & Sandboxing
    MAX_EXECUTION_TIMEOUT_SECONDS: int = 60
    DEFAULT_EXECUTION_TIMEOUT_SECONDS: int = 30
    MAX_SOURCE_CODE_BYTES: int = 524288  # 512 KB
    MAX_CONCURRENT_WORKSPACES: int = 10
    
    # Binary overrides (optional)
    FORGE_BIN_PATH: Optional[str] = None
    ANVIL_BIN_PATH: Optional[str] = None
    SOLC_BIN_PATH: Optional[str] = None

    @model_validator(mode="after")
    def validate_settings(self) -> "WorkerSettings":
        # If Railway or the environment provided PORT, synchronize WORKER_PORT
        if self.PORT is not None:
            self.WORKER_PORT = self.PORT

        # In production, enforce non-empty, non-default secure API key
        is_prod = (self.WORKER_ENV or "").lower() == "production"
        key = (self.FOUNDRY_WORKER_API_KEY or "").strip()
        if is_prod:
            if not key or key in INSECURE_DEV_KEYS or len(key) < 16:
                raise ValueError(
                    "FATAL: In production, FOUNDRY_WORKER_API_KEY must be explicitly configured "
                    "with a secure key (at least 16 characters) and cannot use development default values."
                )
        else:
            # In development/testing, default to the dev key if empty
            if not key:
                self.FOUNDRY_WORKER_API_KEY = "exploitreplay-dev-worker-key"

        return self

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
