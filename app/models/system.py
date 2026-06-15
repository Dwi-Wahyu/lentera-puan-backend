from sqlalchemy import Column, String, Boolean, DateTime
from sqlalchemy.sql import func
from app.database import Base
from app.models.user import generate_cuid

class SystemConfig(Base):
    __tablename__ = "SystemConfig"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    agencyName = Column(String(255), default="Dinas Pemberdayaan Perempuan & Perlindungan Anak")
    region = Column(String(255), default="Provinsi DKI Jakarta - Sektor Selatan")
    maintenanceMode = Column(Boolean, default=False)
    updatedAt = Column(DateTime, default=func.now(), onupdate=func.now(), server_default=func.now())
