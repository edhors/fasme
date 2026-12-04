from functools import lru_cache

from fastapi import Depends, HTTPException

from core.dependencies import get_spice_client
from modules.auth.dependencies import get_current_user_id
from modules.permissions.access_guard import AccessGuard
from modules.permissions.access_guard_writer import AccessGuardWriter


@lru_cache
def get_access_writer() -> AccessGuardWriter:
    return AccessGuardWriter()


def get_access_guard() -> AccessGuard:
    return AccessGuard()


def require_admin(
    user_id: str = Depends(get_current_user_id),
    spice=Depends(get_spice_client),
    guard: AccessGuard = Depends(get_access_guard),
) -> str:
    """Allow only platform admins (SpiceDB platform:main#is_admin). Returns the user id."""
    if not guard.is_admin(user_id, spice):
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return user_id
