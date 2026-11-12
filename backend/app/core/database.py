import os
import logging
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.core.config import settings

logger = logging.getLogger("exploitreplay.database")

# Determine the database engine URL
db_url = settings.DATABASE_URL
# If placeholder from .env.example is still present, fall back to SQLite for local execution
if "your-project-ref" in db_url or not db_url:
    # On serverless platforms (Vercel, AWS Lambda), the filesystem is read-only except /tmp
    if os.getenv("VERCEL") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME"):
        db_url = "sqlite+aiosqlite:////tmp/exploitreplay.db"
    else:
        db_url = "sqlite+aiosqlite:///./exploitreplay.db"

# Convert standard postgres:// or postgresql:// to postgresql+asyncpg:// if needed
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql+asyncpg://", 1)
elif db_url.startswith("postgresql://") and not db_url.startswith("postgresql+asyncpg://"):
    db_url = db_url.replace("postgresql://", "postgresql+asyncpg://", 1)

from sqlalchemy.pool import NullPool

# Configure engine arguments based on environment
engine_kwargs = {
    "echo": False,
    "future": True,
}

if "sqlite" in db_url:
    engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    # Supabase PostgreSQL / PgBouncer Connection Pooler Configuration:
    # 1. PgBouncer in transaction mode (port 6543) does not support prepared statements.
    #    statement_cache_size=0 and prepared_statement_cache_size=0 prevent DuplicatePreparedStatementError.
    # 2. SSL is required by Supabase.
    # 3. Use NullPool to avoid pooled connections being tied to closed asyncio event loops.
    engine_kwargs["connect_args"] = {
        "statement_cache_size": 0,
        "prepared_statement_cache_size": 0,
        "ssl": "require",
    }
    engine_kwargs["poolclass"] = NullPool

# Create the asynchronous database engine
engine = create_async_engine(
    db_url,
    **engine_kwargs
)

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

# Base class for SQLAlchemy ORM models
Base = declarative_base()

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that yields an active database session and ensures cleanup.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

async def init_db() -> None:
    """
    Ensures connectivity to the database on application startup.
    In Supabase PostgreSQL, schema is managed via migrations (not create_all).
    For SQLite local test fixtures, create_all is called as a fallback.
    """
    try:
        if "sqlite" in db_url:
            async with engine.begin() as connection:
                await connection.run_sync(Base.metadata.create_all)
        else:
            # Verify connection to Supabase PostgreSQL without attempting to re-create tables
            async with engine.connect() as connection:
                from sqlalchemy import text
                await connection.execute(text("SELECT 1"))
    except Exception as exc:
        logger.warning("Database init_db warning (non-fatal): %s", exc)
