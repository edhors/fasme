from pydantic import BaseModel


class RoleMember(BaseModel):
    role_id: str
    user_id: str


class ClearanceMember(BaseModel):
    clearance_id: str
    user_id: str


class ClearanceLink(BaseModel):
    higher_clearance_id: str
    lower_clearance_id: str
