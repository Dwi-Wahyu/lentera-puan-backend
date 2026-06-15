from sqlalchemy import Column, String, Integer
from sqlalchemy.orm import relationship
from app.database import Base
from app.models.user import generate_cuid

class SafeHouse(Base):
    __tablename__ = "SafeHouse"

    id = Column(String(25), primary_key=True, default=generate_cuid)
    name = Column(String(255), nullable=False)
    capacity = Column(Integer, nullable=False)
    occupied = Column(Integer, default=0)
    status = Column(String(50), default="TERSEDIA")
    safetyLevel = Column(String(50), default="MEDIUM")
    location = Column(String(500), nullable=True)

    residents = relationship("CrisisReport", back_populates="safe_house")
