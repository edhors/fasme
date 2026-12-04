from pydantic import BaseModel

from shared.schemas.types import NonBlankStr


class RoleMember(BaseModel):
    role_id: NonBlankStr
    user_id: NonBlankStr


class ClearanceMember(BaseModel):
    clearance_id: NonBlankStr
    user_id: NonBlankStr


class ClearanceLink(BaseModel):
    higher_clearance_id: NonBlankStr
    lower_clearance_id: NonBlankStr
