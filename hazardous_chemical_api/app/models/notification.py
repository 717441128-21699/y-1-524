import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, Enum, Text, ForeignKey, Boolean
from sqlalchemy.orm import relationship

from app.database import Base


class NotificationType(str, enum.Enum):
    PERMIT_APPROVED = "permit_approved"
    PERMIT_REJECTED = "permit_rejected"
    APPROVAL_REMINDER = "approval_reminder"
    WAYBILL_GENERATED = "waybill_generated"
    TRANSPORT_REJECTED = "transport_rejected"
    ALERT_GENERATED = "alert_generated"
    ALERT_DISPATCHED = "alert_dispatched"
    ALERT_ESCALATED = "alert_escalated"
    MATERIAL_EXCESS = "material_excess"
    DISPOSAL_ASSIGNED = "disposal_assigned"
    DISPOSAL_COMPLETED = "disposal_completed"
    DISPOSAL_STATUS_CHANGE = "disposal_status_change"


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    notification_no = Column(String(50), unique=True, nullable=False, default=lambda: f"NTF-{uuid.uuid4().hex[:12].upper()}")
    enterprise_id = Column(Integer, ForeignKey("enterprises.id"), nullable=True)
    notification_type = Column(Enum(NotificationType), nullable=False)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    related_entity_type = Column(String(50), nullable=True)
    related_entity_id = Column(Integer, nullable=True)
    target_role = Column(String(50), nullable=True)
    is_read = Column(Boolean, default=False)
    push_attempts = Column(Integer, default=0)
    pushed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    enterprise = relationship("Enterprise", back_populates="notifications")
