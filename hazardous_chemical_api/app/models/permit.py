import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, DateTime, Enum, Text, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship

from app.database import Base


class RiskLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    EXTREME = "extreme"


class ApprovalDepartment(str, enum.Enum):
    SAFETY = "safety"
    ENVIRONMENT = "environment"
    FIRE = "fire"


class ApprovalStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    TIMEOUT = "timeout"


class PermitStatus(str, enum.Enum):
    DRAFT = "draft"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    REVOKED = "revoked"
    EXPIRED = "expired"


class PermitApplication(Base):
    __tablename__ = "permit_applications"

    id = Column(Integer, primary_key=True, index=True)
    application_no = Column(String(50), unique=True, nullable=False, default=lambda: f"PA-{uuid.uuid4().hex[:12].upper()}")
    enterprise_id = Column(Integer, ForeignKey("enterprises.id"), nullable=False)
    chemical_name = Column(String(200), nullable=False)
    chemical_category = Column(String(100), nullable=False)
    annual_production_capacity = Column(Float, nullable=False)
    process_description = Column(Text, nullable=False)
    safety_assessment_score = Column(Float, nullable=True)
    nearby_sensitive_points = Column(JSON, nullable=True)
    risk_level = Column(Enum(RiskLevel), nullable=True)
    recommended_conditions = Column(JSON, nullable=True)
    status = Column(Enum(PermitStatus), default=PermitStatus.DRAFT)
    reject_reason = Column(Text, nullable=True)
    submitted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    enterprise = relationship("Enterprise", backref="permit_applications")
    approval_records = relationship("ApprovalRecord", back_populates="application", cascade="all, delete-orphan")
    permit = relationship("Permit", back_populates="application", uselist=False)


class ApprovalRecord(Base):
    __tablename__ = "approval_records"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("permit_applications.id"), nullable=False)
    department = Column(Enum(ApprovalDepartment), nullable=False)
    approver_name = Column(String(50), nullable=True)
    status = Column(Enum(ApprovalStatus), default=ApprovalStatus.PENDING)
    comment = Column(Text, nullable=True)
    reminded_count = Column(Integer, default=0)
    last_reminded_at = Column(DateTime, nullable=True)
    approved_at = Column(DateTime, nullable=True)
    deadline = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    application = relationship("PermitApplication", back_populates="approval_records")


class Permit(Base):
    __tablename__ = "permits"

    id = Column(Integer, primary_key=True, index=True)
    permit_no = Column(String(50), unique=True, nullable=False, default=lambda: f"PERMIT-{uuid.uuid4().hex[:10].upper()}")
    application_id = Column(Integer, ForeignKey("permit_applications.id"), nullable=False)
    enterprise_id = Column(Integer, ForeignKey("enterprises.id"), nullable=False)
    chemical_name = Column(String(200), nullable=False)
    risk_level = Column(Enum(RiskLevel), nullable=False)
    conditions = Column(JSON, nullable=True)
    valid_from = Column(DateTime, nullable=False)
    valid_until = Column(DateTime, nullable=False)
    status = Column(Enum(PermitStatus), default=PermitStatus.APPROVED)
    issued_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)

    application = relationship("PermitApplication", back_populates="permit")
    enterprise = relationship("Enterprise", back_populates="permits")
