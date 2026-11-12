import os
import logging
from pathlib import Path
from typing import List, Optional, Any, Dict
from pydantic_settings import BaseSettings

logger = logging.getLogger("exploitreplay.config")

# Calculate repository root directory from this file location:
# backend/app/core/config.py -> parents[3] is repository root
CONFIG_FILE_PATH = Path(__file__).resolve()
BACKEND_DIR = CONFIG_FILE_PATH.parents[2]      # <repo_root>/backend
REPO_ROOT_DIR = CONFIG_FILE_PATH.parents[3]    # <repo_root>

ROOT_ENV_PATH = REPO_ROOT_DIR / ".env"
BACKEND_ENV_PATH = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    """
    Centralized application configuration loaded from the canonical root .env file.
    Supports local development, automated testing, and Vercel serverless execution.
    """
    FASTAPI_PORT: int = 8000
    ENVIRONMENT: str = "development"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001,https://exploitreplay.vercel.app"

    # Supabase credentials & database
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""
    DATABASE_URL: str = "sqlite+aiosqlite:///./exploitreplay.db"

    # Storage settings
    STORAGE_BUCKET_CONTRACTS: str = "contracts"
    STORAGE_BUCKET_REPORTS: str = "reports"

    # Development mode auth bypass - strictly fails closed in production
    DEV_AUTH_BYPASS: bool = False

    # Public Demo Mode: enables unauthenticated access for evaluation, judges, and demos
    PUBLIC_DEMO_MODE: bool = True

    # External Foundry Replay Execution Service URL (optional for production EVM replays)
    FOUNDRY_EXECUTION_SERVICE_URL: Optional[str] = None
    FOUNDRY_EXECUTION_SERVICE_API_KEY: Optional[str] = None

    # PayPal API credentials (optional)
    PAYPAL_CLIENT_ID: Optional[str] = None
    PAYPAL_CLIENT_SECRET: Optional[str] = None
    PAYPAL_ENVIRONMENT: str = "sandbox"  # "sandbox" or "live"
    PAYPAL_MODE: Optional[str] = None    # Alias for PAYPAL_ENVIRONMENT if set
    PAYPAL_WEBHOOK_ID: Optional[str] = None
    PAYPAL_CURRENCY: str = "USD"
    PAYMENT_DEMO_MODE: bool = False      # Explicit separated Payment Demonstration Mode

    # Google Gemini model & API key (supports native Google Gemini or OpenRouter-routed Gemini)
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "google/gemini-2.5-flash"
    GEMINI_BASE_URL: Optional[str] = None
    GEMINI_TIMEOUT_SECONDS: float = 30.0

    # Optional public frontend URL for CLI and CORS links
    FRONTEND_URL: Optional[str] = None

    @property
    def active_paypal_environment(self) -> str:
        """Returns normalized PayPal environment: sandbox or live."""
        mode = self.PAYPAL_MODE or self.PAYPAL_ENVIRONMENT or "sandbox"
        return "live" if mode.lower() in ("live", "production") else "sandbox"

    @property
    def cors_origins_list(self) -> List[str]:
        # Split comma-separated CORS origins into a Python list
        origins = [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]
        essential = [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:3001",
            "http://127.0.0.1:3001",
            "https://exploitreplay.vercel.app",
        ]
        for eo in essential:
            if eo not in origins:
                origins.append(eo)
        return origins

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() in ("production", "prod") or bool(os.getenv("VERCEL"))

    def model_post_init(self, __context: Any) -> None:
        """
        Validate environment variables at startup.
        Ensures production safety, fails closed against insecure bypasses,
        and logs non-sensitive startup diagnostics without exposing secrets.
        """
        # 1. Enforce strict auth in production
        if self.is_production and self.DEV_AUTH_BYPASS:
            logger.warning("DEV_AUTH_BYPASS attempted in production. Forcing DEV_AUTH_BYPASS=False to fail closed safely.")
            self.DEV_AUTH_BYPASS = False

        # 2. In production, warn if Supabase URL is not configured
        if self.is_production and not self.SUPABASE_URL:
            logger.warning("SUPABASE_URL is not set in production. Supabase auth and storage will be unavailable.")

    def get_diagnostics(self) -> Dict[str, Any]:
        """
        Returns a sanitized map of configured features and integrations.
        Never exposes raw secrets or tokens.
        """
        return {
            "environment": self.ENVIRONMENT,
            "is_production": self.is_production,
            "dev_auth_bypass": self.DEV_AUTH_BYPASS,
            "public_demo_mode": self.PUBLIC_DEMO_MODE,
            "database_configured": bool(self.DATABASE_URL and "your-project-ref" not in self.DATABASE_URL),
            "database_driver": "sqlite" if "sqlite" in self.DATABASE_URL else "postgresql",
            "supabase_url_configured": bool(self.SUPABASE_URL),
            "supabase_service_role_configured": bool(self.SUPABASE_SERVICE_ROLE_KEY and "your-supabase" not in self.SUPABASE_SERVICE_ROLE_KEY),
            "supabase_jwt_secret_configured": bool(self.SUPABASE_JWT_SECRET and "your-supabase" not in self.SUPABASE_JWT_SECRET),
            "paypal_configured": bool(self.PAYPAL_CLIENT_ID and self.PAYPAL_CLIENT_SECRET),
            "paypal_mode": self.active_paypal_environment,
            "gemini_configured": bool(self.GEMINI_API_KEY),
            "gemini_model": self.GEMINI_MODEL,
            "foundry_service_configured": bool(self.FOUNDRY_EXECUTION_SERVICE_URL),
        }

    # Load canonical root .env first, then backend/.env as fallback
    model_config = {
        "env_file": (
            str(ROOT_ENV_PATH),
            str(BACKEND_ENV_PATH),
            "../.env",
            ".env",
            "backend/.env",
        ),
        "extra": "ignore"
    }


settings = Settings()
