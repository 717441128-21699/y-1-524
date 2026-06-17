from datetime import datetime
from typing import Optional, List, Dict, Any

from pydantic import BaseModel


class PermitApplicationCreate(BaseModel):
    enterprise_id: int
    chemical_name: str
    chemical_category: str
    annual_production_capacity: float
    process_description: str


class RiskAssessmentResult(BaseModel):
    risk_level: str
    safety_assessment_score: float
    nearby_sensitive_points: List[Dict[str, Any]]
    recommended_conditions: List[str]


class ApprovalAction(BaseModel):
    department: str
    approver_name: str
    status: str
    comment: Optional[str] = None


class PermitApplicationOut(BaseModel):
    id: int
    application_no: str
    enterprise_id: int
    chemical_name: str
    chemical_category: str
    annual_production_capacity: float
    process_description: str
    safety_assessment_score: Optional[float]
    nearby_sensitive_points: Optional[List[Dict[str, Any]]]
    risk_level: Optional[str]
    recommended_conditions: Optional[List[str]]
    status: str
    reject_reason: Optional[str]
    submitted_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class ApprovalRecordOut(BaseModel):
    id: int
    application_id: int
    department: str
    approver_name: Optional[str]
    status: str
    comment: Optional[str]
    reminded_count: int
    last_reminded_at: Optional[datetime]
    approved_at: Optional[datetime]
    deadline: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class PermitOut(BaseModel):
    id: int
    permit_no: str
    application_id: int
    enterprise_id: int
    chemical_name: str
    risk_level: str
    conditions: Optional[List[str]]
    valid_from: datetime
    valid_until: datetime
    status: str
    issued_at: datetime

    model_config = {"from_attributes": True}
