from pydantic import BaseModel
from typing import Optional

class CreateSafeHouseRequest(BaseModel):
    name: str
    capacity: int
    occupied: Optional[int] = None
    safetyLevel: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = None

class UpdateSafeHouseRequest(BaseModel):
    name: Optional[str] = None
    capacity: Optional[int] = None
    occupied: Optional[int] = None
    safetyLevel: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = None
