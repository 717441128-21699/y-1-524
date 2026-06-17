import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, DateTime, Enum, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship

from app.database import Base


class ManifestStatus(str, enum.Enum):
    PENDING = "pending"
    IN_TRANSIT = "in_transit"
    RECEIVED = "received"
    PROCESSING = "processing"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class DisposalUnit(Base):
    __tablename__ = "disposal_units"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    qualification_cert = Column(String(100), unique=True, nullable=False)
    cert_valid_until = Column(DateTime, nullable=False)
    disposal_categories = Column(JSON, nullable=False)
    address = Column(String(500), nullable=False)
    district = Column(String(100), nullable=False)
    longitude = Column(Float, nullable=True)
    latitude = Column(Float, nullable=True)
    contact_phone = Column(String(20), nullable=False)
    capacity_remaining = Column(Float, nullable=True)
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)


class DisposalManifest(Base):
    __tablename__ = "disposal_manifests"

    id = Column(Integer, primary_key=True, index=True)
    manifest_no = Column(String(50), unique=True, nullable=False, default=lambda: f"DM-{uuid.uuid4().hex[:12].upper()}")
    enterprise_id = Column(Integer, ForeignKey("enterprises.id"), nullable=False)
    disposal_unit_id = Column(Integer, ForeignKey("disposal_units.id"), nullable=False)
    chemical_name = Column(String(200), nullable=False)
    chemical_category = Column(String(100), nullable=False)
    quantity = Column(Float, nullable=False)
    unit = Column(String(20), nullable=False)
    waste_description = Column(Text, nullable=True)
    transport_vehicle = Column(String(50), nullable=True)
    transport_driver = Column(String(50), nullable=True)
    status = Column(Enum(ManifestStatus), default=ManifestStatus.PENDING)
    dispatched_at = Column(DateTime, nullable=True)
    received_at = Column(DateTime, nullable=True)
    processing_started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    completion_cert = Column(String(500), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    enterprise = relationship("Enterprise", back_populates="disposal_orders", foreign_keys=[enterprise_id])
    disposal_unit = relationship("DisposalUnit", backref="manifests")
