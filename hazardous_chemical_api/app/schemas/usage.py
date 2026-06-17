from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class MaterialRequestCreate(BaseModel):
    enterprise_id: int
    chemical_name: str
    requested_quantity: float
    unit: str
    purpose: Optional[str] = None


class MaterialRequestOut(BaseModel):
    id: int
    request_no: str
    enterprise_id: int
    chemical_name: str
    requested_quantity: float
    unit: str
    purpose: Optional[str]
    historical_avg_monthly: Optional[float]
    current_stock: Optional[float]
    is_excessive: bool
    excess_reason: Optional[str]
    status: str
    supervisor_id: Optional[int]
    supervisor_comment: Optional[str]
    supervisor_action_at: Optional[datetime]
    requested_at: datetime
    fulfilled_at: Optional[datetime]

    model_config = {"from_attributes": True}


class SupervisorAction(BaseModel):
    approved: bool
    comment: Optional[str] = None


class InventoryCreate(BaseModel):
    enterprise_id: int
    chemical_name: str
    quantity: float
    unit: str
    safety_stock: float = 0
    max_capacity: Optional[float] = None


class InventoryOut(BaseModel):
    id: int
    enterprise_id: int
    chemical_name: str
    quantity: float
    unit: str
    safety_stock: float
    max_capacity: Optional[float]
    updated_at: datetime

    model_config = {"from_attributes": True}
