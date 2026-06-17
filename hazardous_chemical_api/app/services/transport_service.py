from datetime import datetime
from typing import Optional, Tuple

from sqlalchemy.orm import Session

from app.models.transport import TransportPlan, Vehicle, Driver, Escort, Waybill, VehicleLocation, VehicleSensorData, TransportStatus
from app.schemas.transport import TransportPlanCreate, QualificationCheckResult, RouteRecommendation
from app.services.route_optimizer import recommend_route
from app.services.notification_service import push_notification, NotificationType


def submit_transport_plan(db: Session, data: TransportPlanCreate) -> Tuple[TransportPlan, QualificationCheckResult, Optional[Waybill]]:
    qual_check = check_qualifications(db, data.driver_id, data.escort_id)
    if not qual_check.all_qualified:
        plan = TransportPlan(
            enterprise_id=data.enterprise_id,
            cargo_name=data.cargo_name,
            cargo_category=data.cargo_category,
            cargo_quantity=data.cargo_quantity,
            cargo_unit=data.cargo_unit,
            origin_address=data.origin_address,
            origin_lng=data.origin_lng,
            origin_lat=data.origin_lat,
            destination_address=data.destination_address,
            dest_lng=data.dest_lng,
            dest_lat=data.dest_lat,
            planned_departure=data.planned_departure,
            planned_arrival=data.planned_arrival,
            vehicle_id=data.vehicle_id,
            driver_id=data.driver_id,
            escort_id=data.escort_id,
            status=TransportStatus.REJECTED,
            rejection_reason=_format_rejection_reason(qual_check),
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)

        push_notification(
            db, data.enterprise_id, NotificationType.TRANSPORT_REJECTED,
            "运输计划被拒绝",
            f"运输计划因资质不合格被拒绝: {plan.rejection_reason}",
            "transport_plan", plan.id, "enterprise"
        )
        return plan, qual_check, None

    plan = TransportPlan(
        enterprise_id=data.enterprise_id,
        cargo_name=data.cargo_name,
        cargo_category=data.cargo_category,
        cargo_quantity=data.cargo_quantity,
        cargo_unit=data.cargo_unit,
        origin_address=data.origin_address,
        origin_lng=data.origin_lng,
        origin_lat=data.origin_lat,
        destination_address=data.destination_address,
        dest_lng=data.dest_lng,
        dest_lat=data.dest_lat,
        planned_departure=data.planned_departure,
        planned_arrival=data.planned_arrival,
        vehicle_id=data.vehicle_id,
        driver_id=data.driver_id,
        escort_id=data.escort_id,
        status=TransportStatus.APPROVED,
    )

    route_result = recommend_route(plan)
    plan.recommended_route = route_result["route_geojson"]
    plan.route_restriction_notes = route_result.get("restriction_notes")

    db.add(plan)
    db.commit()
    db.refresh(plan)

    waybill = Waybill(
        plan_id=plan.id,
        route_geojson=route_result["route_geojson"],
        restricted_segments=route_result.get("restricted_segments"),
        departure_time=data.planned_departure,
        arrival_time=data.planned_arrival,
    )
    db.add(waybill)
    db.commit()
    db.refresh(waybill)

    push_notification(
        db, data.enterprise_id, NotificationType.WAYBILL_GENERATED,
        "电子运单已生成",
        f"运输计划{plan.plan_no}的电子运单号: {waybill.waybill_no}",
        "waybill", waybill.id, "enterprise"
    )

    return plan, qual_check, waybill


def _format_rejection_reason(qual_check: QualificationCheckResult) -> str:
    reasons = []
    if not qual_check.driver_qualified:
        reasons.extend(qual_check.driver_issues)
    if not qual_check.escort_qualified:
        reasons.extend(qual_check.escort_issues)
    return "; ".join(reasons)


def check_qualifications(db: Session, driver_id: int, escort_id: int) -> QualificationCheckResult:
    now = datetime.utcnow()
    driver_issues = []
    escort_issues = []

    driver = db.query(Driver).filter(Driver.id == driver_id).first()
    driver_qualified = True
    if not driver:
        driver_qualified = False
        driver_issues.append("驾驶员不存在")
    else:
        if not driver.hazmat_transport_cert:
            driver_qualified = False
            driver_issues.append("缺少危货运输资格证书")
        if driver.cert_valid_until and driver.cert_valid_until < now:
            driver_qualified = False
            driver_issues.append(f"危货运输资格已过期(过期日期: {driver.cert_valid_until.strftime('%Y-%m-%d')})")

    escort = db.query(Escort).filter(Escort.id == escort_id).first()
    escort_qualified = True
    if not escort:
        escort_qualified = False
        escort_issues.append("押运员不存在")
    else:
        if escort.cert_valid_until and escort.cert_valid_until < now:
            escort_qualified = False
            escort_issues.append(f"押运员资格已过期(过期日期: {escort.cert_valid_until.strftime('%Y-%m-%d')})")

    return QualificationCheckResult(
        driver_qualified=driver_qualified,
        escort_qualified=escort_qualified,
        driver_issues=driver_issues,
        escort_issues=escort_issues,
        all_qualified=driver_qualified and escort_qualified,
    )


def upload_vehicle_location(db: Session, vehicle_id: int, longitude: float, latitude: float,
                             speed: Optional[float] = None, heading: Optional[float] = None) -> VehicleLocation:
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if vehicle:
        vehicle.current_lng = longitude
        vehicle.current_lat = latitude
        db.add(vehicle)

    location = VehicleLocation(
        vehicle_id=vehicle_id,
        longitude=longitude,
        latitude=latitude,
        speed=speed,
        heading=heading,
    )
    db.add(location)
    db.commit()
    db.refresh(location)
    return location


def upload_sensor_data(db: Session, vehicle_id: int, tank_temperature: Optional[float] = None,
                        tank_pressure: Optional[float] = None) -> VehicleSensorData:
    is_anomaly = False
    anomaly_detail = None

    if tank_temperature is not None and tank_temperature > 60:
        is_anomaly = True
        anomaly_detail = f"罐体温度异常: {tank_temperature}°C (阈值60°C)"
    elif tank_pressure is not None and tank_pressure > 2.0:
        is_anomaly = True
        anomaly_detail = f"罐体压力异常: {tank_pressure}MPa (阈值2.0MPa)"

    data = VehicleSensorData(
        vehicle_id=vehicle_id,
        tank_temperature=tank_temperature,
        tank_pressure=tank_pressure,
        is_anomaly=is_anomaly,
        anomaly_detail=anomaly_detail,
    )
    db.add(data)
    db.commit()
    db.refresh(data)
    return data
