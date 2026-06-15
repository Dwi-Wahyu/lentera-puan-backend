from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime
from enum import Enum

class UserRole(str, Enum):
    SUPER_ADMIN = "SUPER_ADMIN"
    DP3A = "DP3A"
    KESRE = "KESRE"
    KONSELOR = "KONSELOR"

class CreateUserRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: UserRole
    nip: Optional[str] = None
    unit: Optional[str] = None

class UpdateUserRequest(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    role: Optional[UserRole] = None
    nip: Optional[str] = None
    unit: Optional[str] = None

class UserResponse(BaseModel):
    id: str
    name: Optional[str]
    email: Optional[str]
    role: str
    nip: Optional[str]
    unit: Optional[str]

    class Config:
        from_attributes = True

class UserDetailResponse(UserResponse):
    createdAt: Optional[datetime]
