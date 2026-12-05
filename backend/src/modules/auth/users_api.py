"""Admin-only user management. Roles and clearances are granted through /permissions."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, SecretStr

from modules.auth.dependencies import get_user_store
from modules.auth.user_store import UserExistsError, UserStore
from modules.permissions.dependencies import require_admin

router = APIRouter(prefix="/users", tags=["users"])


class UserCreate(BaseModel):
    user_id: str
    password: SecretStr  # never echoed or logged


class UserUpdate(BaseModel):
    is_active: bool


class UserOut(BaseModel):
    user_id: str
    is_active: bool


@router.post("", response_model=UserOut, status_code=201)
def create_user(
    body: UserCreate,
    _admin_id: str = Depends(require_admin),
    store: UserStore = Depends(get_user_store),
) -> UserOut:
    try:
        store.create_user(body.user_id, body.password.get_secret_value())
    except UserExistsError as exc:
        raise HTTPException(409, str(exc))
    except ValueError as exc:  # bad id or password length
        raise HTTPException(422, str(exc))
    return UserOut(user_id=body.user_id, is_active=True)


@router.get("", response_model=list[UserOut])
def list_users(
    _admin_id: str = Depends(require_admin),
    store: UserStore = Depends(get_user_store),
) -> list[UserOut]:
    return [UserOut(user_id=u.user_id, is_active=u.is_active) for u in store.list_users()]


# ":path" because user ids may contain "/".
@router.patch("/{user_id:path}", response_model=UserOut)
def update_user(
    user_id: str,
    body: UserUpdate,
    admin_id: str = Depends(require_admin),
    store: UserStore = Depends(get_user_store),
) -> UserOut:
    if store.get_user(user_id) is None:
        raise HTTPException(404, "User not found")
    if user_id == admin_id and not body.is_active:
        raise HTTPException(409, "You cannot deactivate your own account")
    store.set_active(user_id, body.is_active)
    return UserOut(user_id=user_id, is_active=body.is_active)
