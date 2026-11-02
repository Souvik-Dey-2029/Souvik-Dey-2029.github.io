from fastapi import APIRouter
from app.api.v1.health import router as health_router
from app.api.v1.projects import router as projects_router
from app.api.v1.contracts import router as contracts_router
from app.api.v1.analyses import router as analyses_router
from app.api.v1.findings import router as findings_router
from app.api.v1.investigations import router as investigations_router
from app.api.v1.reports import router as reports_router

api_router = APIRouter(prefix="/api/v1")

# Include all sub-routers
api_router.include_router(health_router)
api_router.include_router(projects_router)
api_router.include_router(contracts_router)
api_router.include_router(analyses_router)
api_router.include_router(findings_router)
api_router.include_router(investigations_router)
api_router.include_router(reports_router)

