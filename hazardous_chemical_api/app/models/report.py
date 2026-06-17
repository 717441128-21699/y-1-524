import uuid
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship

from app.database import Base


class DailyReport(Base):
    __tablename__ = "daily_reports"

    id = Column(Integer, primary_key=True, index=True)
    report_no = Column(String(50), unique=True, nullable=False, default=lambda: f"RPT-{uuid.uuid4().hex[:12].upper()}")
    report_date = Column(DateTime, nullable=False)
    total_permits_issued = Column(Integer, default=0)
    total_permits_rejected = Column(Integer, default=0)
    total_transports = Column(Integer, default=0)
    total_alerts = Column(Integer, default=0)
    alerts_resolved = Column(Integer, default=0)
    alerts_escalated = Column(Integer, default=0)
    avg_response_time_minutes = Column(Float, default=0)
    total_disposal_completed = Column(Integer, default=0)
    total_material_requests = Column(Integer, default=0)
    material_excess_count = Column(Integer, default=0)
    compliance_rate = Column(Float, default=0)
    district_statistics = Column(JSON, nullable=True)
    link_statistics = Column(JSON, nullable=True)
    summary = Column(Text, nullable=True)
    generated_at = Column(DateTime, default=datetime.utcnow)


class IncidentRecord(Base):
    __tablename__ = "incident_records"

    id = Column(Integer, primary_key=True, index=True)
    incident_type = Column(String(50), nullable=False)
    related_entity_type = Column(String(50), nullable=True)
    related_entity_id = Column(Integer, nullable=True)
    district = Column(String(100), nullable=True)
    severity = Column(String(20), nullable=True)
    occurred_at = Column(DateTime, nullable=False)
    resolved_at = Column(DateTime, nullable=True)
    response_time_minutes = Column(Float, nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
