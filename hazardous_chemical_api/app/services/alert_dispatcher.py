import math
from datetime import datetime
from typing import List, Dict, Any, Optional

from sqlalchemy.orm import Session

from app.models.monitoring import Alert, AlertDispatch, AlertLevel, AlertStatus, EmergencyTeam
from app.schemas.monitoring import AlertDispatchOut


def dispatch_alert(db: Session, alert: Alert) -> List[AlertDispatch]:
    dispatches = []

    if alert.alert_level in (AlertLevel.CRITICAL, AlertLevel.EMERGENCY):
        nearest_teams = _find_nearest_teams(db, alert.longitude, alert.latitude, alert.district)
        for team in nearest_teams[:2]:
            dispatch = AlertDispatch(
                alert_id=alert.id,
                dispatch_type="emergency_team",
                dispatch_target_id=team.id,
                dispatch_target_name=team.name,
                status=AlertStatus.DISPATCHED,
            )
            db.add(dispatch)
            dispatches.append(dispatch)

    if alert.alert_level in (AlertLevel.WARNING, AlertLevel.CRITICAL, AlertLevel.EMERGENCY):
        traffic_team = _find_nearest_traffic(db, alert.longitude, alert.latitude, alert.district)
        if traffic_team:
            dispatch = AlertDispatch(
                alert_id=alert.id,
                dispatch_type="traffic_police",
                dispatch_target_id=traffic_team.id,
                dispatch_target_name=traffic_team.name,
                status=AlertStatus.DISPATCHED,
            )
            db.add(dispatch)
            dispatches.append(dispatch)

    if dispatches:
        alert.status = AlertStatus.DISPATCHED
        db.add(alert)

    db.commit()
    for d in dispatches:
        db.refresh(d)
    return dispatches


def check_escalation(db: Session, alert_id: int) -> Optional[Alert]:
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        return None

    if alert.status in (AlertStatus.RESOLVED, AlertStatus.CLOSED):
        return alert

    all_dispatches = db.query(AlertDispatch).filter(AlertDispatch.alert_id == alert_id).all()
    any_acknowledged = any(d.acknowledged_at is not None for d in all_dispatches)

    if not any_acknowledged and all_dispatches:
        alert.escalation_count += 1
        alert.status = AlertStatus.ESCALATED
        db.add(alert)
        db.commit()
        db.refresh(alert)

    return alert


def _find_nearest_teams(db: Session, lng: Optional[float], lat: Optional[float], district: Optional[str]) -> List[EmergencyTeam]:
    query = db.query(EmergencyTeam).filter(EmergencyTeam.is_available == 1)
    if district:
        district_teams = query.filter(EmergencyTeam.district == district).all()
        if district_teams:
            if lng is not None and lat is not None:
                district_teams.sort(key=lambda t: _distance(lng, lat, t.base_longitude, t.base_latitude))
            return district_teams

    all_teams = query.all()
    if lng is not None and lat is not None:
        all_teams.sort(key=lambda t: _distance(lng, lat, t.base_longitude, t.base_latitude))
    return all_teams


def _find_nearest_traffic(db: Session, lng: Optional[float], lat: Optional[float], district: Optional[str]) -> Optional[EmergencyTeam]:
    query = db.query(EmergencyTeam).filter(
        EmergencyTeam.is_available == 1,
        EmergencyTeam.team_type == "traffic_police"
    )
    if district:
        team = query.filter(EmergencyTeam.district == district).first()
        if team:
            return team

    teams = query.all()
    if teams and lng is not None and lat is not None:
        teams.sort(key=lambda t: _distance(lng, lat, t.base_longitude, t.base_latitude))
        return teams[0]
    return teams[0] if teams else None


def _distance(lng1: float, lat1: float, lng2: float, lat2: float) -> float:
    return math.sqrt((lng1 - lng2) ** 2 + (lat1 - lat2) ** 2)
