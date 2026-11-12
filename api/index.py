import os
import sys
import logging

current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.abspath(os.path.join(current_dir, "..", "backend"))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

logger = logging.getLogger("exploitreplay.api_entrypoint")

try:
    from app.main import app
    handler = app
except Exception as startup_exc:
    import traceback
    from fastapi import FastAPI
    from fastapi.responses import JSONResponse
    from fastapi.middleware.cors import CORSMiddleware

    tb_str = traceback.format_exc()
    logger.error("FastAPI backend failed to start: %s\n%s", startup_exc, tb_str)

    app = FastAPI(title="ExploitReplay API - Startup Fallback")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.api_route("/{path_name:path}", methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "HEAD", "PATCH"])
    async def startup_error_handler(path_name: str):
        return JSONResponse(
            status_code=500,
            content={
                "error": "FastAPI backend startup error on serverless runtime",
                "detail": str(startup_exc),
                "path": f"/{path_name}",
                "traceback": tb_str.splitlines()[-10:]
            }
        )
    handler = app
