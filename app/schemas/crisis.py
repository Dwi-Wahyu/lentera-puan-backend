from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class CreateCrisisRequest(BaseModel):
    patientId: Optional[str] = None
    reporterId: str
    safeHouseId: Optional[str] = None
    date: Optional[str] = None
    victimInitials: str
    type: str
    status: Optional[str] = None
    priority: Optional[str] = None
    description: Optional[str] = None

class UpdateCrisisRequest(BaseModel):
    patientId: Optional[str] = None
    reporterId: Optional[str] = None
    safeHouseId: Optional[str] = None
    date: Optional[str] = None
    victimInitials: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    description: Optional[str] = None

class CreateInvestigationLogRequest(BaseModel):
    action: str
    notes: Optional[str] = None
