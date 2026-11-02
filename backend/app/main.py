from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import init_db
from app.api.v1.router import api_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager that handles startup and shutdown operations.
    """
    # Initialize database tables on application start
    await init_db()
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

