from fastapi import APIRouter, Depends

from core.dependencies import get_spice_client
from modules.permissions.dependencies import get_access_writer, require_admin
from shared.schemas.permission_schema import ClearanceLink, ClearanceMember, RoleMember

# Every permission-management route is admin-only.
router = APIRouter(
    prefix="/permissions", tags=["permissions"], dependencies=[Depends(require_admin)]
)


@router.post("/role-members", status_code=204)
def add_role_members(
    body: list[RoleMember],
    writer=Depends(get_access_writer),
    spice=Depends(get_spice_client),
) -> None:
    writer.write_role_members([m.model_dump() for m in body], spice)


@router.delete("/role-members", status_code=204)
def remove_role_members(
    body: list[RoleMember],
    writer=Depends(get_access_writer),
    spice=Depends(get_spice_client),
) -> None:
    writer.delete_role_members([m.model_dump() for m in body], spice)


@router.post("/clearance-members", status_code=204)
def add_clearance_members(
    body: list[ClearanceMember],
    writer=Depends(get_access_writer),
    spice=Depends(get_spice_client),
) -> None:
    writer.write_clearance_members([m.model_dump() for m in body], spice)


@router.delete("/clearance-members", status_code=204)
def remove_clearance_members(
    body: list[ClearanceMember],
    writer=Depends(get_access_writer),
    spice=Depends(get_spice_client),
) -> None:
    writer.delete_clearance_members([m.model_dump() for m in body], spice)


@router.post("/clearance-hierarchy", status_code=204)
def add_clearance_hierarchy(
    body: list[ClearanceLink],
    writer=Depends(get_access_writer),
    spice=Depends(get_spice_client),
) -> None:
    writer.write_clearance_hierarchy([m.model_dump() for m in body], spice)


@router.delete("/clearance-hierarchy", status_code=204)
def remove_clearance_hierarchy(
    body: list[ClearanceLink],
    writer=Depends(get_access_writer),
    spice=Depends(get_spice_client),
) -> None:
    writer.delete_clearance_hierarchy([m.model_dump() for m in body], spice)
