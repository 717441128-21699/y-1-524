import math
from datetime import datetime
from typing import Optional, List

from sqlalchemy.orm import Session

from app.models.monitoring import Alert, AlertDispatch, AlertLevel, AlertType, AlertStatus
from app.models.transport import VehicleLocation, Waybill
from app.services.alert_dispatcher import dispatch_alert
from app.services.notification_service import push_notification, NotificationType


DEVIATION_THRESHOLD_METERS = 500
SPEED_LIMIT_KMH = 80


def check_route_deviation(db: Session, vehicle_id: int, lng: float, lat: float) -> Optional[Alert]:
    active_plans = _get_active_waybill_for_vehicle(db, vehicle_id)
    if not active_plans:
        return None

    waybill, plan = active_plans
    route_coords = waybill.route_geojson.get("coordinates", []) if waybill.route_geojson else []

    if not route_coords:
        return None

    min_dist = float("inf")
    for coord in route_coords:
        d = _point_distance(lat, lng, coord[1], coord[0])
        if d < min_dist:
            min_dist = d

    if min_dist > DEVIATION_THRESHOLD_METERS:
        deviation_level = AlertLevel.WARNING
        if min_dist > DEVIATION_THRESHOLD_METERS * 3:
            deviation_level = AlertLevel.CRITICAL
        elif min_dist > DEVIATION_THRESHOLD_METERS * 2:
            deviation_level = AlertLevel.WARNING

        alert = Alert(
            alert_type=AlertType.ROUTE_DEVIATION,
            alert_level=deviation_level,
            vehicle_id=vehicle_id,
            waybill_id=waybill.id,
            description=f"车辆偏离路线{min_dist:.0f}米 (阈值{DEVIATION_THRESHOLD_METERS}米)",
            longitude=lng,
            latitude=lat,
            district=_estimate_district(lng, lat),
        )
        db.add(alert)
        db.commit()
        db.refresh(alert)

        dispatch_alert(db, alert)

        push_notification(
            db, plan.enterprise_id, NotificationType.ALERT_GENERATED,
            "车辆偏离路线告警",
            alert.description,
            "alert", alert.id, "enterprise"
        )

        return alert

    return None


def process_sensor_anomaly(db: Session, vehicle_id: int, anomaly_detail: str) -> Optional[Alert]:
    if not anomaly_detail:
        return None

    active_plans = _get_active_waybill_for_vehicle(db, vehicle_id)
    waybill_id = active_plans[0].id if active_plans else None

    alert_level = AlertLevel.CRITICAL
    if "压力" in anomaly_detail:
        alert_level = AlertLevel.EMERGENCY
    elif "温度" in anomaly_detail:
        alert_level = AlertLevel.CRITICAL

    vehicle_loc = db.query(VehicleLocation).filter(
        VehicleLocation.vehicle_id == vehicle_id
    ).order_by(VehicleLocation.recorded_at.desc()).first()

    lng = vehicle_loc.longitude if vehicle_loc else None
    lat = vehicle_loc.latitude if vehicle_loc else None

    alert = Alert(
        alert_type=AlertType.TEMPERATURE_ANOMALY if "温度" in anomaly_detail else AlertType.PRESSURE_ANOMALY,
        alert_level=alert_level,
        vehicle_id=vehicle_id,
        waybill_id=waybill_id,
        description=anomaly_detail,
        longitude=lng,
        latitude=lat,
        district=_estimate_district(lng, lat) if lng and lat else None,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)

    dispatch_alert(db, alert)

    push_notification(
        db, None, NotificationType.ALERT_GENERATED,
        "车辆传感器异常告警",
        anomaly_detail,
        "alert", alert.id, "monitoring_center"
    )

    return alert


def handle_alert_dispatch(db: Session, dispatch_id: int, action: str, comment: Optional[str] = None) -> AlertDispatch:
    dispatch = db.query(AlertDispatch).filter(AlertDispatch.id == dispatch_id).first()
    if not dispatch:
        raise ValueError(f"派发记录不存在: {dispatch_id}")

    dispatch.response_action = action
    dispatch.acknowledged_at = datetime.utcnow()
    dispatch.status = AlertStatus.HANDLING

    alert = db.query(Alert).filter(Alert.id == dispatch.alert_id).first()

    if action == "resolved":
        dispatch.status = AlertStatus.RESOLVED
        alert.status = AlertStatus.RESOLVED
        alert.resolved_at = datetime.utcnow()
        db.add(alert)

    db.add(dispatch)
    db.commit()
    db.refresh(dispatch)
    return dispatch


def _get_active_waybill_for_vehicle(db: Session, vehicle_id: int):
    from app.models.transport import TransportPlan

    active_plan = db.query(TransportPlan).filter(
        TransportPlan.vehicle_id == vehicle_id,
        TransportPlan.status == TransportStatus.IN_TRANSIT
    ).first()

    if not active_plan:
        return None

    waybill = db.query(Waybill).filter(Waybill.plan_id == active_plan.id).first()
    return (waybill, active_plan) if waybill else None


def _point_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    R = 6371000
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def _estimate_district(lng: float, lat: float) -> str:
    return "default_district"
