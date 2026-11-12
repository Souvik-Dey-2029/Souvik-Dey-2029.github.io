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

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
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
    uvicorn.run("app.main:app", host=settings.WORKER_HOST, port=settings.WORKER_PORT, reload=False)

