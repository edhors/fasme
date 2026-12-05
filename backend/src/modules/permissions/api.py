from authzed.api.v1 import (
    Consistency,
    ReadRelationshipsRequest,
    RelationshipFilter,
    SubjectFilter,
)
from fastapi import APIRouter, Depends

from core.dependencies import get_spice_client
from modules.permissions.access_guard_schema import (
    RELATION_MEMBER,
    RESOURCE_TYPE_CLEARANCE,
    RESOURCE_TYPE_ROLE,
    SUBJECT_TYPE,
)
from modules.permissions.dependencies import get_access_writer, require_admin
from shared.schemas.permission_schema import (
    ClearanceLink,
    ClearanceMember,
    Memberships,
    RoleMember,
)
from shared.schemas.types import ObjectId

# Every permission-management route is admin-only.
router = APIRouter(
    prefix="/permissions", tags=["permissions"], dependencies=[Depends(require_admin)]
)


def _member_of(spice, resource_type: str, user_id: str) -> list[str]:
    """Ids of the roles or clearances the user is directly a member of."""
    request = ReadRelationshipsRequest(
        consistency=Consistency(fully_consistent=True),
        relationship_filter=RelationshipFilter(
            resource_type=resource_type,
            optional_relation=RELATION_MEMBER,
            optional_subject_filter=SubjectFilter(
                subject_type=SUBJECT_TYPE, optional_subject_id=user_id
            ),
        ),
    )
    return sorted(r.relationship.resource.object_id for r in spice.ReadRelationships(request))


# ":path" because user ids may contain "/".
@router.get("/users/{user_id:path}", response_model=Memberships)
def user_memberships(user_id: ObjectId, spice=Depends(get_spice_client)) -> Memberships:
    return Memberships(
        roles=_member_of(spice, RESOURCE_TYPE_ROLE, user_id),
        clearances=_member_of(spice, RESOURCE_TYPE_CLEARANCE, user_id),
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
