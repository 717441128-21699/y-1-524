import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, DateTime, Enum, Text, Boolean, ForeignKey
from sqlalchemy.orm import relationship

from app.database import Base


class EnterpriseType(str, enum.Enum):
    PRODUCTION = "production"
    TRANSPORT = "transport"
    USAGE = "usage"
    DISPOSAL = "disposal"


class Enterprise(Base):
    __tablename__ = "enterprises"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    unified_social_credit = Column(String(18), unique=True, nullable=False)
    enterprise_type = Column(Enum(EnterpriseType), nullable=False)
    legal_person = Column(String(50), nullable=False)
    contact_phone = Column(String(20), nullable=False)
    address = Column(String(500), nullable=False)
    district = Column(String(100), nullable=False)
    longitude = Column(Float, nullable=True)
    latitude = Column(Float, nullable=True)
    qualification_doc = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    permits = relationship("Permit", back_populates="enterprise")
    transport_plans = relationship("TransportPlan", back_populates="enterprise")
    material_requests = relationship("MaterialRequest", back_populates="enterprise")
    disposal_orders = relationship("DisposalManifest", back_populates="enterprise", foreign_keys="[DisposalManifest.enterprise_id]")
    inventories = relationship("Inventory", back_populates="enterprise")
    notifications = relationship("Notification", back_populates="enterprise")


class SensitivePoint(Base):
    __tablename__ = "sensitive_points"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    point_type = Column(String(50), nullable=False)
    longitude = Column(Float, nullable=False)
    latitude = Column(Float, nullable=False)
    radius_meters = Column(Float, default=500.0)
    district = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
