import secrets
from typing import Optional
from fastapi import Header, HTTPException, Security, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.config import settings

bearer_scheme = HTTPBearer(auto_error=False)

def verify_api_key(
    bearer_auth: Optional[HTTPAuthorizationCredentials] = Security(bearer_scheme),
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
) -> str:
    """
    Verifies that the caller provided a valid API key via either:
    1. Authorization: Bearer <key>
    2. X-API-Key: <key>
    Uses constant-time comparison to protect against timing attacks.
    """
    configured_key = settings.FOUNDRY_WORKER_API_KEY
    if not configured_key or configured_key.strip() == "":
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Worker API key is not configured on the execution service.",
        )

    token: Optional[str] = None
    if bearer_auth and bearer_auth.credentials:
        token = bearer_auth.credentials.strip()
    elif x_api_key:
        token = x_api_key.strip()

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication credentials. Provide 'Authorization: Bearer <key>' or 'X-API-Key: <key>'.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Constant-time comparison
    if not secrets.compare_digest(token, configured_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid execution service API key.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return token

