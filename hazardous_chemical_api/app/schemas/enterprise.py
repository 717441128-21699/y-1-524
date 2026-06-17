from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel


class EnterpriseCreate(BaseModel):
    name: str
    unified_social_credit: str
    enterprise_type: str
    legal_person: str
    contact_phone: str
    address: str
    district: str
    longitude: Optional[float] = None
    latitude: Optional[float] = None
    qualification_doc: Optional[str] = None


class EnterpriseOut(BaseModel):
    id: int
    name: str
    unified_social_credit: str
    enterprise_type: str
    legal_person: str
    contact_phone: str
    address: str
    district: str
    longitude: Optional[float]
    latitude: Optional[float]
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class SensitivePointCreate(BaseModel):
    name: str
    point_type: str
    longitude: float
    latitude: float
    radius_meters: float = 500.0
    district: Optional[str] = None


class SensitivePointOut(BaseModel):
    id: int
    name: str
    point_type: str
    longitude: float
    latitude: float
    radius_meters: float
    district: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
