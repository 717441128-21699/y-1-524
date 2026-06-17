from datetime import datetime
from typing import Optional, List, Dict, Any

from pydantic import BaseModel


class TransportPlanCreate(BaseModel):
    enterprise_id: int
    cargo_name: str
    cargo_category: str
    cargo_quantity: float
    cargo_unit: str
    origin_address: str
    origin_lng: float
    origin_lat: float
    destination_address: str
    dest_lng: float
    dest_lat: float
    planned_departure: datetime
    planned_arrival: datetime
    vehicle_id: int
    driver_id: int
    escort_id: int


class VehicleCreate(BaseModel):
    plate_number: str
    vehicle_type: str
    load_capacity: float
    is_hazmat_licensed: bool = False


class DriverCreate(BaseModel):
    name: str
    license_no: str
    hazmat_transport_cert: Optional[str] = None
    cert_valid_until: Optional[datetime] = None
    phone: Optional[str] = None


class EscortCreate(BaseModel):
    name: str
    escort_cert_no: str
    cert_valid_until: Optional[datetime] = None
    phone: Optional[str] = None


class RouteRecommendation(BaseModel):
    route_geojson: Dict[str, Any]
    restricted_segments: List[Dict[str, Any]]
    estimated_duration_minutes: float
    estimated_distance_km: float
    restriction_notes: Optional[str] = None


class QualificationCheckResult(BaseModel):
    driver_qualified: bool
    escort_qualified: bool
    driver_issues: List[str]
    escort_issues: List[str]
    all_qualified: bool


class VehicleLocationUpload(BaseModel):
    vehicle_id: int
    longitude: float
    latitude: float
    speed: Optional[float] = None
    heading: Optional[float] = None


class VehicleSensorUpload(BaseModel):
    vehicle_id: int
    tank_temperature: Optional[float] = None
    tank_pressure: Optional[float] = None


class TransportPlanOut(BaseModel):
    id: int
    plan_no: str
    enterprise_id: int
    cargo_name: str
    cargo_category: str
    cargo_quantity: float
    cargo_unit: str
    origin_address: str
    destination_address: str
    planned_departure: datetime
    planned_arrival: datetime
    recommended_route: Optional[Dict[str, Any]]
    route_restriction_notes: Optional[str]
    status: str
    rejection_reason: Optional[str]
    vehicle_id: Optional[int]
    driver_id: Optional[int]
    escort_id: Optional[int]
    created_at: datetime

    model_config = {"from_attributes": True}


class VehicleOut(BaseModel):
    id: int
    plate_number: str
    vehicle_type: str
    load_capacity: float
    is_hazmat_licensed: bool
    current_lng: Optional[float]
    current_lat: Optional[float]
    is_active: bool

    model_config = {"from_attributes": True}


class DriverOut(BaseModel):
    id: int
    name: str
    license_no: str
    hazmat_transport_cert: Optional[str]
    cert_valid_until: Optional[datetime]
    phone: Optional[str]

    model_config = {"from_attributes": True}


class EscortOut(BaseModel):
    id: int
    name: str
    escort_cert_no: str
    cert_valid_until: Optional[datetime]
    phone: Optional[str]

    model_config = {"from_attributes": True}


class WaybillOut(BaseModel):
    id: int
    waybill_no: str
    plan_id: int
    route_geojson: Optional[Dict[str, Any]]
    restricted_segments: Optional[List[Dict[str, Any]]]
    departure_time: Optional[datetime]
    arrival_time: Optional[datetime]
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}
