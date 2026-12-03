from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from modules.auth.dependencies import get_token_claims, get_user_store
from modules.auth.security import create_access_token, verify_password
from modules.auth.user_store import UserStore

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    user_id: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, store: UserStore = Depends(get_user_store)) -> TokenResponse:
    user = store.get_user(body.user_id)
    password_ok = verify_password(body.password, user.password_hash if user else None)
    if not (user and user.is_active and password_ok):
        # One message for every failure so callers cannot probe which ids exist.
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token, expires_in = create_access_token(user.user_id)
    return TokenResponse(access_token=token, expires_in=expires_in)


@router.post("/logout", status_code=204)
def logout(
    claims: dict = Depends(get_token_claims),
    store: UserStore = Depends(get_user_store),
) -> None:
    store.revoke_token(claims["jti"], claims["exp"])
