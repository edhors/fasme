from fastapi import APIRouter, Depends

from core.dependencies import get_spice_client
from modules.auth.dependencies import get_current_user_id
from modules.permissions.dependencies import get_access_writer
from shared.schemas.permission_schema import ClearanceLink, ClearanceMember, RoleMember

router = APIRouter(prefix="/permissions", tags=["permissions"])

# TODO(auth): all of these must require an admin role once auth exists.


@router.post("/role-members", status_code=204)
def add_role_members(
    body: list[RoleMember],
    _user_id: str = Depends(get_current_user_id),
    writer=Depends(get_access_writer),
    spice=Depends(get_spice_client),
) -> None:
    writer.write_role_members([m.model_dump() for m in body], spice)


@router.post("/clearance-members", status_code=204)
def add_clearance_members(
    body: list[ClearanceMember],
    _user_id: str = Depends(get_current_user_id),
    writer=Depends(get_access_writer),
    spice=Depends(get_spice_client),
) -> None:
    writer.write_clearance_members([m.model_dump() for m in body], spice)


@router.post("/clearance-hierarchy", status_code=204)
def add_clearance_hierarchy(
    body: list[ClearanceLink],
    _user_id: str = Depends(get_current_user_id),
    writer=Depends(get_access_writer),
    spice=Depends(get_spice_client),
) -> None:
    writer.write_clearance_hierarchy([m.model_dump() for m in body], spice)
