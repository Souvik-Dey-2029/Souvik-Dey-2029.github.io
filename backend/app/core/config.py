import os
from typing import List
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """
    Application configuration settings loaded from environment variables.
    """
    FASTAPI_PORT: int = 8000
    ENVIRONMENT: str = "development"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    
    # Supabase credentials
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""
    
    # Database URL: uses SQLite for local dev if not provided
    DATABASE_URL: str = "sqlite+aiosqlite:///./exploitreplay.db"
    
    # Storage settings
    STORAGE_BUCKET_CONTRACTS: str = "contracts"
    STORAGE_BUCKET_REPORTS: str = "reports"
    
    # Dev mode auth bypass when Supabase keys are not yet configured
    DEV_AUTH_BYPASS: bool = True

    @property
    def cors_origins_list(self) -> List[str]:
        # Split comma-separated CORS origins into a Python list
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    model_config = {
        "env_file": ".env",
        "extra": "ignore"
    }

settings = Settings()
