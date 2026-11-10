import pytest
import io
import zipfile
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import init_db
from app.core.config import settings
from app.security.auth import AuthenticatedUser

@pytest.mark.asyncio
async def test_backend_startup_and_health():
    """Verify backend starts and health endpoint returns connected DB."""
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "healthy"
        assert data["database"] == "connected"

@pytest.mark.asyncio
async def test_cors_preflight_and_unauthorized_origin():
    """Verify CORS handles configured frontend origin and blocks disallowed ones."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Expected frontend origin
        allowed_res = await ac.options(
            "/api/v1/visual-analysis/projects",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type,authorization"
            }
        )
        assert allowed_res.status_code == 200
        assert allowed_res.headers.get("access-control-allow-origin") == "http://localhost:3000"

        # Disallowed origin
        disallowed_res = await ac.options(
            "/api/v1/visual-analysis/projects",
            headers={
                "Origin": "https://malicious-attacker.com",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type"
            }
        )
        assert disallowed_res.headers.get("access-control-allow-origin") != "https://malicious-attacker.com"

@pytest.mark.asyncio
async def test_pasted_solidity_submission_and_empty_rejection():
    """Verify pasted source validation and analysis trigger."""
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. Create project
        proj_res = await ac.post("/api/v1/visual-analysis/projects", json={
            "name": "Pasted Code Project",
            "description": "Validation test"
        })
        assert proj_res.status_code == 201
        p_id = proj_res.json()["id"]

        # 2. Reject empty sources
        empty_res = await ac.post(f"/api/v1/visual-analysis/projects/{p_id}/sources", json={
            "files": []
        })
        assert empty_res.status_code == 400

        # 3. Submit valid source
        valid_res = await ac.post(f"/api/v1/visual-analysis/projects/{p_id}/sources", json={
            "files": [{
                "file_name": "Vault.sol",
                "source_code": "pragma solidity ^0.8.20; contract Vault { address public owner; }"
            }]
        })
        assert valid_res.status_code == 200
        assert valid_res.json()["files_count"] == 1

        # 4. Trigger analysis
        analyze_res = await ac.post(f"/api/v1/visual-analysis/projects/{p_id}/analyze")
        assert analyze_res.status_code == 200
        assert analyze_res.json()["status"] == "completed"

@pytest.mark.asyncio
async def test_zip_rejection_without_solidity_files():
    """Verify archive without .sol files is rejected cleanly with a 400 error."""
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        proj_res = await ac.post("/api/v1/visual-analysis/projects", json={"name": "No Sol Project"})
        assert proj_res.status_code == 201
        p_id = proj_res.json()["id"]

        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w") as zf:
            zf.writestr("README.md", "# No Solidity Here")
            zf.writestr("config.json", "{}")
        zip_buf.seek(0)

        upload_res = await ac.post(
            f"/api/v1/visual-analysis/projects/{p_id}/upload-zip",
            files={"file": ("no_sol.zip", zip_buf.getvalue(), "application/zip")}
        )
        assert upload_res.status_code == 400
        assert "No Solidity source files" in upload_res.json()["detail"]

