from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from core.dependencies import get_spice_client
from modules.auth.dependencies import (
    get_current_user_id,
    get_login_limiter,
    get_token_claims,
    get_user_store,
)
from modules.auth.rate_limit import LoginLimiter
from modules.auth.security import create_access_token, verify_password
from modules.auth.user_store import UserStore
from modules.permissions.access_guard import AccessGuard
from modules.permissions.dependencies import get_access_guard

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    user_id: str = Field(max_length=64)
    password: str = Field(max_length=1024)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class CurrentUser(BaseModel):
    user_id: str
    is_admin: bool


@router.post("/login", response_model=TokenResponse)
def login(
    body: LoginRequest,
    request: Request,
    store: UserStore = Depends(get_user_store),
    limiter: LoginLimiter = Depends(get_login_limiter),
) -> TokenResponse:
    address = request.client.host if request.client else "unknown"
    wait = limiter.acquire(address, body.user_id)
    if wait:
        raise HTTPException(
            429, "Too many failed logins, try again later", headers={"Retry-After": str(wait)}
        )
    user = store.get_user(body.user_id)
    password_ok = verify_password(body.password, user.password_hash if user else None)
    if not (user and user.is_active and password_ok):
        # One message for every failure so callers cannot probe which ids exist.
        raise HTTPException(status_code=401, detail="Invalid credentials")
    limiter.succeeded(address, body.user_id)
    token, expires_in = create_access_token(user.user_id)
    return TokenResponse(access_token=token, expires_in=expires_in)


@router.get("/me", response_model=CurrentUser)
def me(
    user_id: str = Depends(get_current_user_id),
    spice=Depends(get_spice_client),
    guard: AccessGuard = Depends(get_access_guard),
) -> CurrentUser:
    """Who the token belongs to, so a client can pick which screens to show."""
    return CurrentUser(user_id=user_id, is_admin=guard.is_admin(user_id, spice))


@router.post("/logout", status_code=204)
def logout(
    claims: dict = Depends(get_token_claims),
    store: UserStore = Depends(get_user_store),
) -> None:
    store.revoke_token(claims["jti"], claims["exp"])
