import os
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router
from app.core.config import settings

def create_app() -> FastAPI:
    app = FastAPI(
        title="ExploitReplay Remote Foundry Execution Worker",
        description="Isolated, ephemeral EVM sandbox execution service powered by Foundry (forge & anvil).",
        version="1.0.0",
        docs_url="/docs" if settings.WORKER_ENV != "production" else None,
        redoc_url=None,
    )

    # In production, restrict CORS: backend communicates server-to-server with Bearer token
    # Allow configured origins or reject wildcard with credentials
    allowed_origins = os.getenv("ALLOWED_ORIGINS", "").split(",")
    allowed_origins = [o.strip() for o in allowed_origins if o.strip()]
    if not allowed_origins:
        allowed_origins = ["*"] if settings.WORKER_ENV != "production" else []

    if allowed_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=allowed_origins,
            allow_credentials=True if allowed_origins != ["*"] else False,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type", "X-API-Key"],
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "InternalServerError",
                "message": "An unexpected error occurred during sandbox execution.",
                "detail": str(exc) if settings.WORKER_ENV != "production" else "Check worker logs.",
            },
        )

    app.include_router(router)
    return app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    # Support Railway $PORT or WORKER_PORT with single worker
    bind_port = int(os.getenv("PORT", str(settings.WORKER_PORT)))
    uvicorn.run("app.main:app", host=settings.WORKER_HOST, port=bind_port, workers=1, reload=False)
