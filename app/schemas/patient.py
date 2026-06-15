from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum

class PatientCategory(str, Enum):
    IBU_HAMIL = "IBU_HAMIL"
    BALITA = "BALITA"
    ANAK = "ANAK"
    IBU_MENYUSUI = "IBU_MENYUSUI"
    UMUM = "UMUM"

class CreatePatientRequest(BaseModel):
    name: str
    nik: str
    category: PatientCategory
    nutritionStatus: Optional[str] = None

class UpdatePatientRequest(BaseModel):
    name: Optional[str] = None
    nik: Optional[str] = None
    category: Optional[PatientCategory] = None
    nutritionStatus: Optional[str] = None

class PatientResponse(BaseModel):
    id: str
    name: str
    nik: str
    category: str
    lastCheckup: Optional[datetime]
    nutritionStatus: Optional[str]
    createdAt: datetime
    updatedAt: datetime

    class Config:
        from_attributes = True
