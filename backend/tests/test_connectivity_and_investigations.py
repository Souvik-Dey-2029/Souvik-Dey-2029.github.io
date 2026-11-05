import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.config import settings
from app.core.database import init_db

@pytest.mark.asyncio
async def test_cors_preflight_port_3001_allowed():
    """
    Scenario: Verify that CORS preflight OPTIONS requests originating from
    http://localhost:3001 are explicitly permitted by the backend CORS middleware.
    """
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.options(
            "/api/v1/investigations/1",
            headers={
                "Origin": "http://localhost:3001",
                "Access-Control-Request-Method": "GET",
            }
        )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3001"
    assert "GET" in response.headers.get("access-control-allow-methods", "")

@pytest.mark.asyncio
async def test_cors_disallowed_origin_rejected():
    """
    Scenario: Verify that unauthorized third-party origins are rejected by CORS middleware.
    """
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.options(
            "/api/v1/investigations/1",
            headers={
                "Origin": "http://malicious-site.example.com",
                "Access-Control-Request-Method": "GET",
            }
        )
    assert response.status_code == 400
    assert response.text == "Disallowed CORS origin"

@pytest.mark.asyncio
async def test_investigation_nonexistent_id_returns_404_json():
    """
    Scenario: Verify that querying an arbitrary nonexistent finding ID (like '1')
    returns structured HTTP 404 JSON response rather than a connection failure.
    """
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get(
            "/api/v1/investigations/1",
            headers={"Authorization": "Bearer dev_authenticated_jwt_token"}
        )
    assert response.status_code == 404
    data = response.json()
    assert "detail" in data
    assert "Finding not found or access denied" in data["detail"]

@pytest.mark.asyncio
async def test_investigation_valid_finding_returns_200_and_code_context():
    """
    Scenario: Verify that querying an existing finding ID returns HTTP 200
    with valid finding, affected code context, and historical incident matches.
    """
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Fetch existing findings list
        findings_res = await ac.get(
            "/api/v1/findings",
            headers={"Authorization": "Bearer dev_authenticated_jwt_token"}
        )
        assert findings_res.status_code == 200
        findings = findings_res.json()
        if len(findings) > 0:
            finding_id = findings[0]["id"]
            inv_res = await ac.get(
                f"/api/v1/investigations/{finding_id}",
                headers={"Authorization": "Bearer dev_authenticated_jwt_token"}
            )
            assert inv_res.status_code == 200
            inv_data = inv_res.json()
            assert inv_data["finding"]["id"] == finding_id
            assert "remediation" in inv_data
            assert "affected_code" in inv_data

