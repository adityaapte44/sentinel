import uuid

from pydantic import BaseModel, ConfigDict, EmailStr

from app.models.enums import UserRole


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: UserRole = UserRole.INSPECTOR


class UserOut(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: UserRole
    org_id: uuid.UUID
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class OrgSignup(BaseModel):
    org_name: str
    admin_email: EmailStr
    admin_password: str
    admin_full_name: str
