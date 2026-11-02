from typing import Optional, Dict, Any
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from pydantic import BaseModel
from app.core.config import settings

# HTTP Bearer scheme with auto_error=False to support fallback/dev mode
security = HTTPBearer(auto_error=False)

class AuthenticatedUser(BaseModel):
    """
    Holds claims extracted from the verified Supabase JWT.
    """
    user_id: str
    email: Optional[str] = None
    role: str = "authenticated"

# Default mock user used strictly for local development when Supabase is unconfigured
MOCK_DEV_USER = AuthenticatedUser(
    user_id="00000000-0000-0000-0000-000000000001",
    email="dev@exploitreplay.local",
    role="authenticated"
)

async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> AuthenticatedUser:
    """
    Validates the Supabase JWT Bearer token and returns the authenticated user identity.
    """
    if credentials is None:
        # If no credentials provided, check if dev auth bypass is enabled
        if settings.DEV_AUTH_BYPASS and settings.ENVIRONMENT == "development":
            return MOCK_DEV_USER
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization Bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    # If Supabase JWT Secret is configured, verify signature
    if settings.SUPABASE_JWT_SECRET:
        try:
            payload: Dict[str, Any] = jwt.decode(
                token,
                settings.SUPABASE_JWT_SECRET,
                algorithms=["HS256"],
                options={"verify_aud": False}  # Supabase tokens usually have aud="authenticated"
            )
            user_id = payload.get("sub")
            if not user_id:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token: missing subject claim."
                )
            return AuthenticatedUser(
                user_id=user_id,
                email=payload.get("email"),
                role=payload.get("role", "authenticated")
            )
        except jwt.PyJWTError as e:
            if settings.DEV_AUTH_BYPASS and settings.ENVIRONMENT == "development":
                return MOCK_DEV_USER
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Token verification failed: {str(e)}"
            )

    # In development mode without JWT secret, decode unverified payload or fallback
    try:
        unverified_payload = jwt.decode(token, options={"verify_signature": False})
        user_id = unverified_payload.get("sub") or MOCK_DEV_USER.user_id
        return AuthenticatedUser(
            user_id=user_id,
            email=unverified_payload.get("email", MOCK_DEV_USER.email),
            role=unverified_payload.get("role", "authenticated")
        )
    except Exception:
        if settings.DEV_AUTH_BYPASS:
            return MOCK_DEV_USER
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token."
        )

