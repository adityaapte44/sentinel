import uuid
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import UserRole


def _fits_bcrypt(password: str) -> str:
    if len(password.encode("utf-8")) > 72:
        raise ValueError("Password must be at most 72 bytes")
    return password


Password = Annotated[str, Field(min_length=8), AfterValidator(_fits_bcrypt)]


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    email: EmailStr
    password: Password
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
    admin_password: Password
    admin_full_name: str
