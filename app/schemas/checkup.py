from pydantic import BaseModel
from typing import Optional

class CreateCheckupRequest(BaseModel):
    patientId: str
    date: Optional[str] = None     # ISO date string
    status: str
    notes: Optional[str] = None

class UpdateCheckupRequest(BaseModel):
    date: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None
