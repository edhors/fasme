from pydantic import BaseModel

from shared.schemas.types import ObjectId


class RoleMember(BaseModel):
    role_id: ObjectId
    user_id: ObjectId


class ClearanceMember(BaseModel):
    clearance_id: ObjectId
    user_id: ObjectId


class Memberships(BaseModel):
    roles: list[str]
    clearances: list[str]


class ClearanceLink(BaseModel):
    higher_clearance_id: ObjectId
    lower_clearance_id: ObjectId
