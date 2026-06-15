from sqlalchemy import Column, String, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import uuid

def generate_cuid():
    return str(uuid.uuid4()).replace("-", "")[:25]

class User(Base):
    __tablename__ = "User"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    name = Column(String(255), nullable=True)
    email = Column(String(255), unique=True, nullable=True)
    password = Column(String(255), nullable=True)
    role = Column(String(50), default="DP3A")
    nip = Column(String(100), unique=True, nullable=True)
    unit = Column(String(255), nullable=True)
    emailVerified = Column(DateTime, nullable=True)
    image = Column(String(255), nullable=True)
    createdAt = Column(DateTime, default=func.now(), server_default=func.now())
    updatedAt = Column(DateTime, default=func.now(), onupdate=func.now(), server_default=func.now())

    reports = relationship("CrisisReport", back_populates="reporter", foreign_keys="CrisisReport.reporterId")
    interventions = relationship("InterventionSession", back_populates="counselor")
    audit_logs = relationship("AuditLog", back_populates="user")


class AuditLog(Base):
    __tablename__ = "AuditLog"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    userId = Column(String(25), ForeignKey("User.id", ondelete="SET NULL"), nullable=True)
    action = Column(String(255))
    resource = Column(String(255), nullable=True)
    details = Column(Text, nullable=True)
    ipAddress = Column(String(100), nullable=True)
    createdAt = Column(DateTime, default=func.now(), server_default=func.now())

    user = relationship("User", back_populates="audit_logs")
