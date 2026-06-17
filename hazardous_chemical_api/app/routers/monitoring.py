from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.monitoring import Alert, AlertDispatch, AlertStatus, EmergencyTeam
from app.schemas.monitoring import AlertOut, AlertDispatchOut, AlertHandleAction, EmergencyTeamCreate, EmergencyTeamOut
from app.services.monitoring_service import handle_alert_dispatch
from app.services.alert_dispatcher import check_escalation

router = APIRouter(prefix="/monitoring", tags=["实时监控"])


@router.get("/alerts/", response_model=List[AlertOut], summary="告警列表")
def list_alerts(skip: int = 0, limit: int = 50, alert_level: Optional[str] = None, status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Alert)
    if alert_level:
        from app.models.monitoring import AlertLevel
        query = query.filter(Alert.alert_level == AlertLevel(alert_level))
    if status:
        query = query.filter(Alert.status == AlertStatus(status))
    return query.order_by(Alert.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/alerts/{alert_id}", response_model=AlertOut, summary="告警详情")
def get_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="告警不存在")
    return alert


@router.get("/alerts/{alert_id}/dispatches", response_model=List[AlertDispatchOut], summary="告警派发记录")
def list_alert_dispatches(alert_id: int, db: Session = Depends(get_db)):
    return db.query(AlertDispatch).filter(AlertDispatch.alert_id == alert_id).order_by(AlertDispatch.dispatched_at).all()


@router.post("/dispatches/{dispatch_id}/handle", response_model=AlertDispatchOut, summary="处理告警派发")
def handle_dispatch(dispatch_id: int, action: AlertHandleAction, db: Session = Depends(get_db)):
    try:
        return handle_alert_dispatch(db, dispatch_id, action.action, action.comment)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/alerts/{alert_id}/escalate", response_model=AlertOut, summary="检查告警升级")
def escalate_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = check_escalation(db, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="告警不存在")
    return alert


@router.post("/emergency-teams/", response_model=EmergencyTeamOut, summary="创建应急队伍")
def create_emergency_team(data: EmergencyTeamCreate, db: Session = Depends(get_db)):
    team = EmergencyTeam(**data.model_dump())
    db.add(team)
    db.commit()
    db.refresh(team)
    return team


@router.get("/emergency-teams/", response_model=List[EmergencyTeamOut], summary="应急队伍列表")
def list_emergency_teams(skip: int = 0, limit: int = 50, team_type: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(EmergencyTeam)
    if team_type:
        query = query.filter(EmergencyTeam.team_type == team_type)
    return query.offset(skip).limit(limit).all()
