from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models import UserRole, UserStatus


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    username: str
    role: UserRole
    status: UserStatus
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    status: Optional[UserStatus] = None
    is_active: Optional[bool] = None
    role: Optional[UserRole] = None
