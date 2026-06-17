import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, DateTime, Enum, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship

from app.database import Base


class AlertLevel(str, enum.Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


class AlertType(str, enum.Enum):
    ROUTE_DEVIATION = "route_deviation"
    SPEED_VIOLATION = "speed_violation"
    TEMPERATURE_ANOMALY = "temperature_anomaly"
    PRESSURE_ANOMALY = "pressure_anomaly"
    OVERSTAY = "overstay"
    UNAUTHORIZED_STOP = "unauthorized_stop"


class AlertStatus(str, enum.Enum):
    PENDING = "pending"
    DISPATCHED = "dispatched"
    HANDLING = "handling"
    RESOLVED = "resolved"
    ESCALATED = "escalated"
    CLOSED = "closed"


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    alert_no = Column(String(50), unique=True, nullable=False, default=lambda: f"ALT-{uuid.uuid4().hex[:12].upper()}")
    alert_type = Column(Enum(AlertType), nullable=False)
    alert_level = Column(Enum(AlertLevel), nullable=False)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=True)
    waybill_id = Column(Integer, ForeignKey("waybills.id"), nullable=True)
    description = Column(Text, nullable=False)
    longitude = Column(Float, nullable=True)
    latitude = Column(Float, nullable=True)
    district = Column(String(100), nullable=True)
    status = Column(Enum(AlertStatus), default=AlertStatus.PENDING)
    escalation_count = Column(Integer, default=0)
    resolved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    dispatches = relationship("AlertDispatch", back_populates="alert", cascade="all, delete-orphan")


class AlertDispatch(Base):
    __tablename__ = "alert_dispatches"

    id = Column(Integer, primary_key=True, index=True)
    alert_id = Column(Integer, ForeignKey("alerts.id"), nullable=False)
    dispatch_type = Column(String(50), nullable=False)
    dispatch_target_id = Column(Integer, nullable=False)
    dispatch_target_name = Column(String(100), nullable=False)
    dispatched_at = Column(DateTime, default=datetime.utcnow)
    acknowledged_at = Column(DateTime, nullable=True)
    response_action = Column(Text, nullable=True)
    status = Column(Enum(AlertStatus), default=AlertStatus.DISPATCHED)

    alert = relationship("Alert", back_populates="dispatches")


class EmergencyTeam(Base):
    __tablename__ = "emergency_teams"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    team_type = Column(String(50), nullable=False)
    district = Column(String(100), nullable=False)
    base_longitude = Column(Float, nullable=False)
    base_latitude = Column(Float, nullable=False)
    contact_phone = Column(String(20), nullable=False)
    is_available = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
