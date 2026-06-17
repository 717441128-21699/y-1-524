from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.transport import TransportPlan, Vehicle, Driver, Escort, Waybill, VehicleLocation, TransportStatus
from app.schemas.transport import (
    TransportPlanCreate, TransportPlanOut, VehicleCreate, VehicleOut,
    DriverCreate, DriverOut, EscortCreate, EscortOut, WaybillOut,
    VehicleLocationUpload, VehicleSensorUpload, QualificationCheckResult
)
from app.services.transport_service import submit_transport_plan, check_qualifications, upload_vehicle_location, upload_sensor_data

router = APIRouter(prefix="/transport", tags=["运输管理"])


@router.post("/vehicles/", response_model=VehicleOut, summary="注册车辆")
def create_vehicle(data: VehicleCreate, db: Session = Depends(get_db)):
    existing = db.query(Vehicle).filter(Vehicle.plate_number == data.plate_number).first()
    if existing:
        raise HTTPException(status_code=400, detail="车牌号已存在")
    vehicle = Vehicle(**data.model_dump())
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    return vehicle


@router.get("/vehicles/", response_model=List[VehicleOut], summary="车辆列表")
def list_vehicles(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    return db.query(Vehicle).offset(skip).limit(limit).all()


@router.post("/drivers/", response_model=DriverOut, summary="注册驾驶员")
def create_driver(data: DriverCreate, db: Session = Depends(get_db)):
    driver = Driver(**data.model_dump())
    db.add(driver)
    db.commit()
    db.refresh(driver)
    return driver


@router.get("/drivers/", response_model=List[DriverOut], summary="驾驶员列表")
def list_drivers(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    return db.query(Driver).offset(skip).limit(limit).all()


@router.post("/escorts/", response_model=EscortOut, summary="注册押运员")
def create_escort(data: EscortCreate, db: Session = Depends(get_db)):
    escort = Escort(**data.model_dump())
    db.add(escort)
    db.commit()
    db.refresh(escort)
    return escort


@router.get("/escorts/", response_model=List[EscortOut], summary="押运员列表")
def list_escorts(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    return db.query(Escort).offset(skip).limit(limit).all()


@router.post("/plans/", summary="申报运输计划")
def create_transport_plan(data: TransportPlanCreate, db: Session = Depends(get_db)):
    plan, qual_check, waybill = submit_transport_plan(db, data)
    result = {
        "plan": TransportPlanOut.model_validate(plan).model_dump(),
        "qualification_check": qual_check.model_dump(),
    }
    if waybill:
        result["waybill"] = WaybillOut.model_validate(waybill).model_dump()
    return result


@router.get("/plans/", response_model=List[TransportPlanOut], summary="运输计划列表")
def list_plans(skip: int = 0, limit: int = 50, status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(TransportPlan)
    if status:
        query = query.filter(TransportPlan.status == TransportStatus(status))
    return query.order_by(TransportPlan.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/plans/{plan_id}", response_model=TransportPlanOut, summary="运输计划详情")
def get_plan(plan_id: int, db: Session = Depends(get_db)):
    plan = db.query(TransportPlan).filter(TransportPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="运输计划不存在")
    return plan


@router.get("/waybills/{waybill_id}", response_model=WaybillOut, summary="电子运单详情")
def get_waybill(waybill_id: int, db: Session = Depends(get_db)):
    waybill = db.query(Waybill).filter(Waybill.id == waybill_id).first()
    if not waybill:
        raise HTTPException(status_code=404, detail="电子运单不存在")
    return waybill


@router.get("/waybills/", response_model=List[WaybillOut], summary="电子运单列表")
def list_waybills(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    return db.query(Waybill).order_by(Waybill.created_at.desc()).offset(skip).limit(limit).all()


@router.post("/check-qualifications", response_model=QualificationCheckResult, summary="校验资质")
def verify_qualifications(driver_id: int, escort_id: int, db: Session = Depends(get_db)):
    return check_qualifications(db, driver_id, escort_id)


@router.post("/vehicle-location/", summary="上传车辆定位")
def post_vehicle_location(data: VehicleLocationUpload, db: Session = Depends(get_db)):
    from app.services.monitoring_service import check_route_deviation

    location = upload_vehicle_location(db, data.vehicle_id, data.longitude, data.latitude, data.speed, data.heading)
    deviation_alert = check_route_deviation(db, data.vehicle_id, data.longitude, data.latitude)

    result = {"location_recorded": True, "vehicle_id": data.vehicle_id}
    if deviation_alert:
        result["alert"] = {"alert_no": deviation_alert.alert_no, "type": deviation_alert.alert_type.value, "level": deviation_alert.alert_level.value}
    return result


@router.post("/vehicle-sensor/", summary="上传罐体传感器数据")
def post_vehicle_sensor(data: VehicleSensorUpload, db: Session = Depends(get_db)):
    from app.services.monitoring_service import process_sensor_anomaly

    sensor = upload_sensor_data(db, data.vehicle_id, data.tank_temperature, data.tank_pressure)
    result = {"sensor_recorded": True, "is_anomaly": sensor.is_anomaly}

    if sensor.is_anomaly:
        alert = process_sensor_anomaly(db, data.vehicle_id, sensor.anomaly_detail)
        result["alert"] = {"alert_no": alert.alert_no, "type": alert.alert_type.value, "level": alert.alert_level.value}
    return result
