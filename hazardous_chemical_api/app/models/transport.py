import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, DateTime, Enum, Text, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship

from app.database import Base


class TransportStatus(str, enum.Enum):
    DRAFT = "draft"
    APPROVED = "approved"
    REJECTED = "rejected"
    IN_TRANSIT = "in_transit"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TransportPlan(Base):
    __tablename__ = "transport_plans"

    id = Column(Integer, primary_key=True, index=True)
    plan_no = Column(String(50), unique=True, nullable=False, default=lambda: f"TP-{uuid.uuid4().hex[:12].upper()}")
    enterprise_id = Column(Integer, ForeignKey("enterprises.id"), nullable=False)
    cargo_name = Column(String(200), nullable=False)
    cargo_category = Column(String(100), nullable=False)
    cargo_quantity = Column(Float, nullable=False)
    cargo_unit = Column(String(20), nullable=False)
    origin_address = Column(String(500), nullable=False)
    origin_lng = Column(Float, nullable=False)
    origin_lat = Column(Float, nullable=False)
    destination_address = Column(String(500), nullable=False)
    dest_lng = Column(Float, nullable=False)
    dest_lat = Column(Float, nullable=False)
    planned_departure = Column(DateTime, nullable=False)
    planned_arrival = Column(DateTime, nullable=False)
    recommended_route = Column(JSON, nullable=True)
    route_restriction_notes = Column(Text, nullable=True)
    status = Column(Enum(TransportStatus), default=TransportStatus.DRAFT)
    rejection_reason = Column(Text, nullable=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=True)
    escort_id = Column(Integer, ForeignKey("escorts.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    enterprise = relationship("Enterprise", back_populates="transport_plans")
    vehicle = relationship("Vehicle", back_populates="transport_plans")
    driver = relationship("Driver", back_populates="transport_plans")
    escort = relationship("Escort", back_populates="transport_plans")
    waybill = relationship("Waybill", back_populates="plan", uselist=False)


class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, index=True)
    plate_number = Column(String(20), unique=True, nullable=False)
    vehicle_type = Column(String(50), nullable=False)
    load_capacity = Column(Float, nullable=False)
    is_hazmat_licensed = Column(Boolean, default=False)
    current_lng = Column(Float, nullable=True)
    current_lat = Column(Float, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    transport_plans = relationship("TransportPlan", back_populates="vehicle")
    sensor_data = relationship("VehicleSensorData", back_populates="vehicle", cascade="all, delete-orphan")
    location_records = relationship("VehicleLocation", back_populates="vehicle", cascade="all, delete-orphan")


class Driver(Base):
    __tablename__ = "drivers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    license_no = Column(String(50), unique=True, nullable=False)
    hazmat_transport_cert = Column(String(100), nullable=True)
    cert_valid_until = Column(DateTime, nullable=True)
    phone = Column(String(20), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    transport_plans = relationship("TransportPlan", back_populates="driver")


class Escort(Base):
    __tablename__ = "escorts"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    escort_cert_no = Column(String(100), unique=True, nullable=False)
    cert_valid_until = Column(DateTime, nullable=True)
    phone = Column(String(20), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    transport_plans = relationship("TransportPlan", back_populates="escort")


class Waybill(Base):
    __tablename__ = "waybills"

    id = Column(Integer, primary_key=True, index=True)
    waybill_no = Column(String(50), unique=True, nullable=False, default=lambda: f"WB-{uuid.uuid4().hex[:12].upper()}")
    plan_id = Column(Integer, ForeignKey("transport_plans.id"), nullable=False)
    route_geojson = Column(JSON, nullable=True)
    restricted_segments = Column(JSON, nullable=True)
    departure_time = Column(DateTime, nullable=True)
    arrival_time = Column(DateTime, nullable=True)
    actual_departure = Column(DateTime, nullable=True)
    actual_arrival = Column(DateTime, nullable=True)
    status = Column(Enum(TransportStatus), default=TransportStatus.APPROVED)
    created_at = Column(DateTime, default=datetime.utcnow)

    plan = relationship("TransportPlan", back_populates="waybill")


class VehicleLocation(Base):
    __tablename__ = "vehicle_locations"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False)
    longitude = Column(Float, nullable=False)
    latitude = Column(Float, nullable=False)
    speed = Column(Float, nullable=True)
    heading = Column(Float, nullable=True)
    recorded_at = Column(DateTime, default=datetime.utcnow)

    vehicle = relationship("Vehicle", back_populates="location_records")


class VehicleSensorData(Base):
    __tablename__ = "vehicle_sensor_data"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False)
    tank_temperature = Column(Float, nullable=True)
    tank_pressure = Column(Float, nullable=True)
    is_anomaly = Column(Boolean, default=False)
    anomaly_detail = Column(Text, nullable=True)
    recorded_at = Column(DateTime, default=datetime.utcnow)

    vehicle = relationship("Vehicle", back_populates="sensor_data")
