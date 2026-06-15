from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
from app.models.user import generate_cuid

class InterventionSession(Base):
    __tablename__ = "InterventionSession"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    patientId = Column(String(25), ForeignKey("Patient.id", ondelete="CASCADE"), nullable=False)
    reportId = Column(String(25), ForeignKey("CrisisReport.id", ondelete="SET NULL"), nullable=True)
    counselorId = Column(String(25), ForeignKey("User.id"), nullable=False)
    date = Column(DateTime, nullable=False)
    time = Column(String(10), nullable=False)
    type = Column(String(100), nullable=False)
    status = Column(String(50), default="MENDATANG")

    patient = relationship("Patient", back_populates="interventions")
    report = relationship("CrisisReport", back_populates="interventions")
    counselor = relationship("User", back_populates="interventions")
