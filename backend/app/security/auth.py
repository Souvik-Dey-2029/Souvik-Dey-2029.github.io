from typing import Optional, Dict, Any
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from jwt import PyJWKClient
from pydantic import BaseModel
from app.core.config import settings

# HTTP Bearer authentication scheme
security = HTTPBearer(auto_error=False)

class AuthenticatedUser(BaseModel):
    """
    Holds authenticated user identity and claims extracted from a verified Supabase JWT.
    """
    user_id: str
    email: Optional[str] = None
    role: str = "authenticated"

# Public Demo User for unauthenticated evaluator and hackathon access
DEMO_PUBLIC_USER = AuthenticatedUser(
    user_id="00000000-0000-0000-0000-000000000001",
    email="evaluator@exploitreplay.demo",
    role="demo"
)

# Default mock user used strictly for local development when external Supabase keys are not set
MOCK_DEV_USER = AuthenticatedUser(
    user_id="00000000-0000-0000-0000-000000000001",
    email="auditor@exploitreplay.local",
    role="authenticated"
)

# Cached PyJWKClient instance for asymmetric Supabase keys (RS256/ES256)
_jwks_client: Optional[PyJWKClient] = None

def get_jwks_client() -> Optional[PyJWKClient]:
    """
    Returns a cached PyJWKClient pointing to the Supabase JWKS endpoint.
    """
    global _jwks_client
    if _jwks_client is None and settings.SUPABASE_URL:
        jwks_url = f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/.well-known/jwks.json"
        _jwks_client = PyJWKClient(jwks_url, cache_keys=True, max_cached_keys=16)
    return _jwks_client

async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> AuthenticatedUser:
    """
    Validates Supabase JWT access tokens independently, verifying signatures, expiration, and claims.
    """
    # 1. Check if Authorization header with Bearer token is provided
    if credentials is None:
        if settings.PUBLIC_DEMO_MODE:
            return DEMO_PUBLIC_USER
        if not settings.is_production and settings.DEV_AUTH_BYPASS:
            return MOCK_DEV_USER
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization Bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials.strip()

    # 2. Allow demo token or dev offline token
    if token in ("demo_public_bearer_token", "dev_authenticated_jwt_token", "anonymous"):
        if settings.PUBLIC_DEMO_MODE:
            return DEMO_PUBLIC_USER
        if not settings.is_production:
            return MOCK_DEV_USER

    # 3. Parse unverified JWT header to inspect the signing algorithm
    try:
        header = jwt.get_unverified_header(token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed authentication token header.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    alg = header.get("alg", "HS256")

    # 4. Determine signing key and verify token
    payload: Optional[Dict[str, Any]] = None

    if alg == "HS256":
        # Symmetric verification using Supabase JWT Secret
        if not settings.SUPABASE_JWT_SECRET:
            if settings.is_production:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Server authentication misconfigured: SUPABASE_JWT_SECRET is required for HS256."
                )
            # In offline development without secret, allow mock dev user
            return MOCK_DEV_USER

        try:
            payload = jwt.decode(
                token,
                settings.SUPABASE_JWT_SECRET,
                algorithms=["HS256"],
                options={"verify_signature": True, "verify_exp": True, "verify_aud": False}
            )
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication token has expired.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except jwt.InvalidSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token signature.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except jwt.PyJWTError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Token verification failed: {str(e)}",
                headers={"WWW-Authenticate": "Bearer"},
            )

    elif alg in ("RS256", "ES256"):
        # Asymmetric verification using Supabase JWKS endpoint
        jwks_client = get_jwks_client()
        if not jwks_client:
            if settings.is_production:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Server authentication misconfigured: SUPABASE_URL is required for asymmetric token verification."
                )
            return MOCK_DEV_USER

        try:
            signing_key = jwks_client.get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=[alg],
                options={"verify_signature": True, "verify_exp": True, "verify_aud": False}
            )
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication token has expired.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except jwt.InvalidSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token signature.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except jwt.PyJWTError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Token verification failed: {str(e)}",
                headers={"WWW-Authenticate": "Bearer"},
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Unsupported token algorithm: {alg}",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 5. Validate mandatory claims from verified payload
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token payload could not be verified.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Subject claim (user UUID) is required
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: missing subject claim.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Validate audience if present (Supabase sets aud to 'authenticated')
    aud = payload.get("aud")
    if aud and aud != "authenticated":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token audience claim.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return AuthenticatedUser(
        user_id=str(user_id),
        email=payload.get("email"),
        role=payload.get("role", "authenticated")
    )
