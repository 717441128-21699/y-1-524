from datetime import datetime
from typing import Optional, List, Dict, Any

from pydantic import BaseModel


class DisposalRequestCreate(BaseModel):
    enterprise_id: int
    chemical_name: str
    chemical_category: str
    quantity: float
    unit: str
    waste_description: Optional[str] = None


class DisposalUnitCreate(BaseModel):
    name: str
    qualification_cert: str
    cert_valid_until: datetime
    disposal_categories: List[str]
    address: str
    district: str
    longitude: Optional[float] = None
    latitude: Optional[float] = None
    contact_phone: str
    capacity_remaining: Optional[float] = None


class DisposalUnitOut(BaseModel):
    id: int
    name: str
    qualification_cert: str
    cert_valid_until: datetime
    disposal_categories: List[str]
    address: str
    district: str
    longitude: Optional[float]
    latitude: Optional[float]
    contact_phone: str
    capacity_remaining: Optional[float]
    is_active: int

    model_config = {"from_attributes": True}


class DisposalManifestOut(BaseModel):
    id: int
    manifest_no: str
    enterprise_id: int
    disposal_unit_id: int
    chemical_name: str
    chemical_category: str
    quantity: float
    unit: str
    waste_description: Optional[str]
    transport_vehicle: Optional[str]
    transport_driver: Optional[str]
    status: str
    dispatched_at: Optional[datetime]
    received_at: Optional[datetime]
    processing_started_at: Optional[datetime]
    completed_at: Optional[datetime]
    completion_cert: Optional[str]
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class DisposalStatusUpdate(BaseModel):
    status: str
    notes: Optional[str] = None
    completion_cert: Optional[str] = None
