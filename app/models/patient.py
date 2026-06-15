from sqlalchemy import Column, String, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
from app.models.user import generate_cuid

class Patient(Base):
    __tablename__ = "Patient"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    name = Column(String(255), nullable=False)
    nik = Column(String(50), unique=True, nullable=False)
    category = Column(String(50), nullable=False)
    lastCheckup = Column(DateTime, nullable=True)
    nutritionStatus = Column(String(50), default="NORMAL")
    createdAt = Column(DateTime, default=func.now(), server_default=func.now())
    updatedAt = Column(DateTime, default=func.now(), onupdate=func.now(), server_default=func.now())

    checkups = relationship("MedicalCheckup", back_populates="patient", cascade="all, delete")
    crisis_reports = relationship("CrisisReport", back_populates="patient")
    interventions = relationship("InterventionSession", back_populates="patient", cascade="all, delete")
