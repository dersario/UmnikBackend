from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

RoleCode = Literal["dispatcher", "analyst", "manager", "admin"]


class AdminUserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    full_name: str = Field(..., min_length=1, max_length=255)
    email: str | None = Field(default=None, max_length=255)
    password: str = Field(..., min_length=8, max_length=256)
    role_code: RoleCode


class AdminUserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    email: str | None = Field(default=None, max_length=255)
    role_code: RoleCode | None = None
    is_active: bool | None = None


class AdminResetPasswordRequest(BaseModel):
    new_password: str = Field(..., min_length=8, max_length=256)


class AdminUserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    full_name: str
    email: str | None = None
    role_code: RoleCode | str
    auth_provider: str
    is_active: bool
    failed_login_attempts: int
    locked_until: datetime | None = None
    created_at: datetime
    updated_at: datetime


class AdminUserListResponse(BaseModel):
    items: list[AdminUserRead] = Field(default_factory=list)
    total: int = Field(..., ge=0)
