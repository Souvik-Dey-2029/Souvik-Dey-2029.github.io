import pytest
import time
import jwt
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.config import settings
from app.core.database import init_db

TEST_JWT_SECRET = "super-secret-supabase-test-key-32-bytes!!"

@pytest.fixture(autouse=True)
def setup_test_jwt_secret(monkeypatch):
    """
    Sets up a consistent JWT secret for automated authentication tests.
    """
    monkeypatch.setattr(settings, "SUPABASE_JWT_SECRET", TEST_JWT_SECRET)
    monkeypatch.setattr(settings, "DEV_AUTH_BYPASS", False)
    monkeypatch.setattr(settings, "PUBLIC_DEMO_MODE", False)
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")

def create_test_token(user_id: str, email: str = "test@example.com", expires_in: int = 3600, secret: str = TEST_JWT_SECRET, aud: str = "authenticated"):
    """
    Generates an HS256 JWT token mimicking Supabase Auth access tokens.
    """
    payload = {
        "sub": user_id,
        "email": email,
        "aud": aud,
        "role": "authenticated",
        "iat": int(time.time()),
        "exp": int(time.time()) + expires_in,
    }
    return jwt.encode(payload, secret, algorithm="HS256")

@pytest.mark.asyncio
async def test_valid_jwt_authenticates_successfully():
    """
    Verifies that a valid signed JWT is accepted and grants access to protected routes.
    """
    await init_db()
    token = create_test_token("00000000-0000-0000-0000-000000000001", "alice@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/projects", headers=headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)

@pytest.mark.asyncio
async def test_expired_jwt_rejected_with_401():
    """
    Verifies that an expired JWT is rejected with status 401 and an explicit expiration message.
    """
    await init_db()
    # Expired 100 seconds ago
    expired_token = create_test_token("00000000-0000-0000-0000-000000000001", expires_in=-100)
    headers = {"Authorization": f"Bearer {expired_token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/projects", headers=headers)
    assert response.status_code == 401
    assert "expired" in response.json()["detail"].lower()

@pytest.mark.asyncio
async def test_invalid_signature_jwt_rejected_with_401():
    """
    Verifies that a JWT signed with the wrong key is rejected with status 401.
    """
    await init_db()
    invalid_token = create_test_token("00000000-0000-0000-0000-000000000001", secret="wrong-secret-key-1234567890123456")
    headers = {"Authorization": f"Bearer {invalid_token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/projects", headers=headers)
    assert response.status_code == 401
    assert "signature" in response.json()["detail"].lower()

@pytest.mark.asyncio
async def test_missing_token_rejected_when_bypass_disabled():
    """
    Verifies that requests without an Authorization header are rejected with 401 in production mode.
    """
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/projects")
    assert response.status_code == 401
    assert "missing" in response.json()["detail"].lower()

@pytest.mark.asyncio
async def test_malformed_token_rejected():
    """
    Verifies that completely invalid string tokens return status 401.
    """
    await init_db()
    headers = {"Authorization": "Bearer not-a-valid-jwt-token"}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/projects", headers=headers)
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_token_missing_subject_claim_rejected():
    """
    Verifies that a token without 'sub' subject claim is rejected with 401.
    """
    await init_db()
    payload = {
        "email": "ghost@example.com",
        "aud": "authenticated",
        "exp": int(time.time()) + 3600
    }
    token = jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/projects", headers=headers)
    assert response.status_code == 401
    assert "subject" in response.json()["detail"].lower()

@pytest.mark.asyncio
async def test_resource_ownership_enforcement():
    """
    Verifies that User B cannot access or modify projects owned by User A.
    """
    await init_db()
    from app.core.database import engine
    from sqlalchemy import text
    async with engine.begin() as conn:
        dialect_name = engine.dialect.name
        if dialect_name == "postgresql":
            for uid, email in [("11111111-1111-4111-a111-111111111111", "user_a@example.com"), ("22222222-2222-4222-a222-222222222222", "user_b@example.com")]:
                await conn.execute(text(f"INSERT INTO auth.users (id, aud, role, email) VALUES ('{uid}'::uuid, 'authenticated', 'authenticated', '{email}') ON CONFLICT (id) DO NOTHING;"))
    user_a_token = create_test_token("11111111-1111-4111-a111-111111111111", "user_a@example.com")
    user_b_token = create_test_token("22222222-2222-4222-a222-222222222222", "user_b@example.com")

    headers_a = {"Authorization": f"Bearer {user_a_token}"}
    headers_b = {"Authorization": f"Bearer {user_b_token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. User A creates a project
        create_res = await ac.post("/api/v1/projects", json={
            "name": "User A Private Vault",
            "description": "Confidential security review"
        }, headers=headers_a)
        assert create_res.status_code == 201
        project_id = create_res.json()["id"]

        # 2. User A can retrieve their own project
        get_res_a = await ac.get(f"/api/v1/projects/{project_id}", headers=headers_a)
        assert get_res_a.status_code == 200
        assert get_res_a.json()["id"] == project_id

        # 3. User B attempts to access User A's project -> must be denied (404)
        get_res_b = await ac.get(f"/api/v1/projects/{project_id}", headers=headers_b)
        assert get_res_b.status_code == 404
        assert "not found" in get_res_b.json()["detail"].lower() or "permission" in get_res_b.json()["detail"].lower()

        # 4. User B attempts to delete User A's project -> must be denied (404)
        del_res_b = await ac.delete(f"/api/v1/projects/{project_id}", headers=headers_b)
        assert del_res_b.status_code == 404



@pytest.mark.asyncio
async def test_public_demo_mode_allows_unauthenticated_access(monkeypatch):
    """
    Verifies that when PUBLIC_DEMO_MODE is True, unauthenticated visitors
    get access to the API without an Authorization header or login prompt.
    """
    monkeypatch.setattr(settings, "PUBLIC_DEMO_MODE", True)
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/projects")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
