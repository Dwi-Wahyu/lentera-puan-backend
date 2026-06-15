from pydantic import BaseModel, EmailStr
from typing import Optional

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class UserInToken(BaseModel):
    id: str
    name: Optional[str]
    email: Optional[str]
    role: str

    class Config:
        from_attributes = True

class LoginResponse(BaseModel):
    access_token: str
    user: UserInToken
