from functools import lru_cache

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from core.config import settings
from modules.auth.rate_limit import LoginLimiter
from modules.auth.security import decode_token
from modules.auth.user_store import UserStore

_bearer = HTTPBearer(auto_error=False)


def _unauthorized(detail: str = "Not authenticated") -> HTTPException:
    return HTTPException(
        status_code=401, detail=detail, headers={"WWW-Authenticate": "Bearer"}
    )


@lru_cache
def get_user_store() -> UserStore:
    return UserStore(settings.auth_db_path)


@lru_cache
def get_login_limiter() -> LoginLimiter:
    return LoginLimiter()


def get_token_claims(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    store: UserStore = Depends(get_user_store),
) -> dict:
    """Verified claims of the bearer token; 401 if missing, invalid, expired or revoked."""
    if credentials is None:
        raise _unauthorized()
    try:
        claims = decode_token(credentials.credentials)
    except jwt.PyJWTError:
        raise _unauthorized("Invalid or expired token")
    if store.is_revoked(claims["jti"]):
        raise _unauthorized("Token has been revoked")
    user = store.get_user(claims["sub"])
    if user is None or not user.is_active:
        raise _unauthorized("Invalid or expired token")
    return claims


def get_current_user_id(claims: dict = Depends(get_token_claims)) -> str:
    # The user id comes only from a verified token, never from a client-supplied header.
    return claims["sub"]
