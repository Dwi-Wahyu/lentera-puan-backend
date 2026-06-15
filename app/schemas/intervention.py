from pydantic import BaseModel
from typing import Optional

class CreateInterventionRequest(BaseModel):
    patientId: str
    reportId: Optional[str] = None
    counselorId: str
    date: str       # ISO date string
    time: str
    type: str
    status: Optional[str] = None

class UpdateInterventionRequest(BaseModel):
    patientId: Optional[str] = None
    reportId: Optional[str] = None
    counselorId: Optional[str] = None
    date: Optional[str] = None
    time: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
