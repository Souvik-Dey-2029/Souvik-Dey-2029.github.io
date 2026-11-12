import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import init_db, AsyncSessionLocal
from app.api.v1.router import api_router
from app.services.exploit_corpus import seed_incident_corpus

logger = logging.getLogger("exploitreplay.main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager that handles startup and shutdown operations.
    """
    # Log sanitized startup diagnostics (no secret values)
    diag = settings.get_diagnostics()
    logger.info(
        "ExploitReplay starting [env=%s, db=%s, supabase=%s, paypal=%s, gemini=%s (%s)]",
        diag["environment"],
        diag["database_driver"],
        diag["supabase_url_configured"],
        diag["paypal_configured"],
        diag["gemini_configured"],
        diag["gemini_model"],
    )

    # Initialize database tables on application start
    try:
        await init_db()
    except Exception as exc:
        logger.error("Failed to initialize database during startup: %s", exc)

    # Seed historical exploit corpus
    try:
        async with AsyncSessionLocal() as session:
            await seed_incident_corpus(session)
    except Exception as exc:
        logger.error("Failed to seed incident corpus during startup: %s", exc)
    yield

# Create the FastAPI instance
app = FastAPI(
    title="ExploitReplay API",
    description="Smart-contract security investigation platform combining static analysis, historical exploit intelligence, and controlled testing.",
    version="1.0.0",
    lifespan=lifespan
)

# Configure Cross-Origin Resource Sharing (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list or ["*"],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register versioned API router
app.include_router(api_router)

@app.get("/", tags=["Root"])
async def root():
    """
    Root endpoint returning service identity and docs link.
    """
    return {
        "service": "ExploitReplay Security Engine API",
        "version": "1.0.0",
        "documentation": "/docs"
    }
