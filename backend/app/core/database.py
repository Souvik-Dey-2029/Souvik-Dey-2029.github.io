import os
import logging
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.core.config import settings

logger = logging.getLogger("exploitreplay.database")

# Determine the database engine URL
db_url = settings.DATABASE_URL
# If placeholder from .env.example is still present or empty, fall back to SQLite for local execution
if not db_url or "your-project-ref" in db_url:
    db_url = "sqlite+aiosqlite:///./exploitreplay.db"

# On serverless platforms (Vercel, AWS Lambda), the filesystem is read-only except /tmp
if "sqlite" in db_url and (os.getenv("VERCEL") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME")):
    db_url = "sqlite+aiosqlite:////tmp/exploitreplay.db"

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

_db_initialized = False

async def ensure_db_initialized() -> None:
    """
    Guarantees database schema is initialized on first access (especially on serverless cold starts).
    """
    global _db_initialized
    if not _db_initialized:
        await init_db()
        _db_initialized = True

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that yields an active database session and ensures cleanup.
    """
    await ensure_db_initialized()
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

async def init_db() -> None:
    """
    Ensures connectivity to the database and registers all entity models.
    In Supabase PostgreSQL, schema is managed via migrations.
    For SQLite (local or serverless /tmp), create_all creates all registered tables.
    """
    try:
        # Import entities to ensure all SQLAlchemy models register on Base.metadata
        import app.models.entities  # noqa: F401
        if "sqlite" in db_url:
            async with engine.begin() as connection:
                await connection.run_sync(Base.metadata.create_all)
            logger.info("SQLite database schema initialized at %s", db_url)
        else:
            # Verify connection to Supabase PostgreSQL without attempting to re-create tables
            async with engine.connect() as connection:
                from sqlalchemy import text
                await connection.execute(text("SELECT 1"))
    except Exception as exc:
        logger.warning("Database init_db warning (non-fatal): %s", exc)
