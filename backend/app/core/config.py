import os
from typing import List, Optional, Any
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """
    Application configuration settings loaded from environment variables.
    Supports both local development and Vercel serverless production deployment.
    """
    FASTAPI_PORT: int = 8000
    ENVIRONMENT: str = "development"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001"
    
    # Supabase credentials
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""
    
    # Database URL: uses SQLite for local dev if not provided.
    # In production on Vercel, must be Supabase / Postgres (e.g. Transaction Pooler or direct asyncpg connection).
    DATABASE_URL: str = "sqlite+aiosqlite:///./exploitreplay.db"
    
    # Storage settings
    STORAGE_BUCKET_CONTRACTS: str = "contracts"
    STORAGE_BUCKET_REPORTS: str = "reports"
    
    # Dev mode auth bypass - strictly fails closed in production
    DEV_AUTH_BYPASS: bool = False

    # External Foundry Replay Execution Service URL (optional for production EVM replays)
    FOUNDRY_EXECUTION_SERVICE_URL: Optional[str] = None
    FOUNDRY_EXECUTION_SERVICE_API_KEY: Optional[str] = None

    # PayPal API credentials
    PAYPAL_CLIENT_ID: Optional[str] = None
    PAYPAL_CLIENT_SECRET: Optional[str] = None
    PAYPAL_ENVIRONMENT: str = "sandbox"  # "sandbox" or "live"
    PAYPAL_MODE: Optional[str] = None    # Alias for PAYPAL_ENVIRONMENT if set
    PAYPAL_WEBHOOK_ID: Optional[str] = None
    PAYPAL_CURRENCY: str = "USD"
    PAYMENT_DEMO_MODE: bool = False      # Explicit separated Payment Demonstration Mode

    # Google Gemini API configuration (Optional AI Assistant)
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "google/gemini-2.5-flash"
    GEMINI_BASE_URL: Optional[str] = None
    GEMINI_TIMEOUT_SECONDS: float = 25.0

    @property
    def active_paypal_environment(self) -> str:
        """Returns normalized PayPal environment: sandbox or live."""
        mode = self.PAYPAL_MODE or self.PAYPAL_ENVIRONMENT or "sandbox"
        return "live" if mode.lower() in ("live", "production") else "sandbox"

    @property
    def cors_origins_list(self) -> List[str]:
        # Split comma-separated CORS origins into a Python list
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    def model_post_init(self, __context: Any) -> None:
        if self.is_production and self.DEV_AUTH_BYPASS:
            raise ValueError("DEV_AUTH_BYPASS cannot be True in production environments.")

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() in ("production", "prod") or bool(os.getenv("VERCEL"))

    model_config = {
        "env_file": ("../.env", ".env", "backend/.env"),
        "extra": "ignore"
    }

settings = Settings()
