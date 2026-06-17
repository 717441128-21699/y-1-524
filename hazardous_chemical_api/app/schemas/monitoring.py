from datetime import datetime
from typing import Optional, List, Dict, Any

from pydantic import BaseModel


class AlertOut(BaseModel):
    id: int
    alert_no: str
    alert_type: str
    alert_level: str
    vehicle_id: Optional[int]
    waybill_id: Optional[int]
    description: str
    longitude: Optional[float]
    latitude: Optional[float]
    district: Optional[str]
    status: str
    escalation_count: int
    resolved_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class AlertDispatchOut(BaseModel):
    id: int
    alert_id: int
    dispatch_type: str
    dispatch_target_id: int
    dispatch_target_name: str
    dispatched_at: datetime
    acknowledged_at: Optional[datetime]
    response_action: Optional[str]
    status: str

    model_config = {"from_attributes": True}


class AlertHandleAction(BaseModel):
    dispatch_id: int
    action: str
    comment: Optional[str] = None


class EmergencyTeamCreate(BaseModel):
    name: str
    team_type: str
    district: str
    base_longitude: float
    base_latitude: float
    contact_phone: str


class EmergencyTeamOut(BaseModel):
    id: int
    name: str
    team_type: str
    district: str
    base_longitude: float
    base_latitude: float
    contact_phone: str
    is_available: int

    model_config = {"from_attributes": True}
