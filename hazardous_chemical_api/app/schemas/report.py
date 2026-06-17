from datetime import datetime
from typing import Optional, List, Dict, Any

from pydantic import BaseModel


class DailyReportOut(BaseModel):
    id: int
    report_no: str
    report_date: datetime
    total_permits_issued: int
    total_permits_rejected: int
    total_transports: int
    total_alerts: int
    alerts_resolved: int
    alerts_escalated: int
    avg_response_time_minutes: float
    total_disposal_completed: int
    total_material_requests: int
    material_excess_count: int
    compliance_rate: float
    district_statistics: Optional[Dict[str, Any]]
    link_statistics: Optional[Dict[str, Any]]
    summary: Optional[str]
    generated_at: datetime

    model_config = {"from_attributes": True}


class ReportQuery(BaseModel):
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    district: Optional[str] = None
