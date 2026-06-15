from sqlalchemy import Column, String, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
from app.models.user import generate_cuid

class CrisisReport(Base):
    __tablename__ = "CrisisReport"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    patientId = Column(String(25), ForeignKey("Patient.id"), nullable=True)
    reporterId = Column(String(25), ForeignKey("User.id"), nullable=False)
    safeHouseId = Column(String(25), ForeignKey("SafeHouse.id"), nullable=True)
    date = Column(DateTime, server_default=func.now())
    victimInitials = Column(String(100), nullable=False)
    type = Column(String(100), nullable=False)
    status = Column(String(50), default="BARU")
    priority = Column(String(50), default="MEDIUM")
    description = Column(Text, nullable=True)
    createdAt = Column(DateTime, default=func.now(), server_default=func.now())
    updatedAt = Column(DateTime, default=func.now(), onupdate=func.now(), server_default=func.now())

    patient = relationship("Patient", back_populates="crisis_reports")
    reporter = relationship("User", back_populates="reports", foreign_keys=[reporterId])
    safe_house = relationship("SafeHouse", back_populates="residents")
    evidences = relationship("Evidence", back_populates="report", cascade="all, delete")
    logs = relationship("InvestigationLog", back_populates="report", cascade="all, delete")
    interventions = relationship("InterventionSession", back_populates="report")


class Evidence(Base):
    __tablename__ = "Evidence"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    reportId = Column(String(25), ForeignKey("CrisisReport.id", ondelete="CASCADE"), nullable=False)
    url = Column(String(500), nullable=False)
    type = Column(String(100), nullable=False)

    report = relationship("CrisisReport", back_populates="evidences")


class InvestigationLog(Base):
    __tablename__ = "InvestigationLog"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    reportId = Column(String(25), ForeignKey("CrisisReport.id", ondelete="CASCADE"), nullable=False)
    action = Column(String(255), nullable=False)
    notes = Column(Text, nullable=True)
    createdAt = Column(DateTime, server_default=func.now())

    report = relationship("CrisisReport", back_populates="logs")
