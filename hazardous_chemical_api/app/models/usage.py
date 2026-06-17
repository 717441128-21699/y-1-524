import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, DateTime, Enum, Text, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship

from app.database import Base


class RequestStatus(str, enum.Enum):
    PENDING = "pending"
    AUTO_APPROVED = "auto_approved"
    SUPERVISOR_APPROVAL_REQUIRED = "supervisor_approval_required"
    SUPERVISOR_APPROVED = "supervisor_approved"
    SUPERVISOR_REJECTED = "supervisor_rejected"
    FULFILLED = "fulfilled"
    CANCELLED = "cancelled"


class MaterialRequest(Base):
    __tablename__ = "material_requests"

    id = Column(Integer, primary_key=True, index=True)
    request_no = Column(String(50), unique=True, nullable=False, default=lambda: f"MR-{uuid.uuid4().hex[:12].upper()}")
    enterprise_id = Column(Integer, ForeignKey("enterprises.id"), nullable=False)
    chemical_name = Column(String(200), nullable=False)
    requested_quantity = Column(Float, nullable=False)
    unit = Column(String(20), nullable=False)
    purpose = Column(Text, nullable=True)
    historical_avg_monthly = Column(Float, nullable=True)
    current_stock = Column(Float, nullable=True)
    is_excessive = Column(Boolean, default=False)
    excess_reason = Column(Text, nullable=True)
    status = Column(Enum(RequestStatus), default=RequestStatus.PENDING)
    supervisor_id = Column(Integer, nullable=True)
    supervisor_comment = Column(Text, nullable=True)
    supervisor_action_at = Column(DateTime, nullable=True)
    requested_at = Column(DateTime, default=datetime.utcnow)
    fulfilled_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    enterprise = relationship("Enterprise", back_populates="material_requests")


class Inventory(Base):
    __tablename__ = "inventories"

    id = Column(Integer, primary_key=True, index=True)
    enterprise_id = Column(Integer, ForeignKey("enterprises.id"), nullable=False)
    chemical_name = Column(String(200), nullable=False)
    quantity = Column(Float, nullable=False, default=0)
    unit = Column(String(20), nullable=False)
    safety_stock = Column(Float, nullable=False, default=0)
    max_capacity = Column(Float, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    enterprise = relationship("Enterprise", back_populates="inventories")


class UsageRecord(Base):
    __tablename__ = "usage_records"

    id = Column(Integer, primary_key=True, index=True)
    enterprise_id = Column(Integer, ForeignKey("enterprises.id"), nullable=False)
    chemical_name = Column(String(200), nullable=False)
    quantity = Column(Float, nullable=False)
    unit = Column(String(20), nullable=False)
    usage_date = Column(DateTime, nullable=False)
    recorded_at = Column(DateTime, default=datetime.utcnow)
