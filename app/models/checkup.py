from sqlalchemy import Column, String, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
from app.models.user import generate_cuid

class MedicalCheckup(Base):
    __tablename__ = "MedicalCheckup"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    patientId = Column(String(25), ForeignKey("Patient.id", ondelete="CASCADE"), nullable=False)
    date = Column(DateTime, server_default=func.now())
    notes = Column(Text, nullable=True)
    status = Column(String(50), nullable=False)

    patient = relationship("Patient", back_populates="checkups")
