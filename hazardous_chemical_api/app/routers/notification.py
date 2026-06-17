from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.notification import Notification, NotificationType
from app.schemas.notification import NotificationOut, NotificationQuery

router = APIRouter(prefix="/notifications", tags=["通知推送"])


@router.get("/", response_model=List[NotificationOut], summary="通知列表")
def list_notifications(query: NotificationQuery = Depends(), db: Session = Depends(get_db)):
    q = db.query(Notification)
    if query.enterprise_id:
        q = q.filter(Notification.enterprise_id == query.enterprise_id)
    if query.notification_type:
        q = q.filter(Notification.notification_type == NotificationType(query.notification_type))
    if query.is_read is not None:
        q = q.filter(Notification.is_read == query.is_read)
    return q.order_by(Notification.created_at.desc()).offset(query.skip).limit(query.limit).all()


@router.get("/{notification_id}", response_model=NotificationOut, summary="通知详情")
def get_notification(notification_id: int, db: Session = Depends(get_db)):
    notification = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notification:
        raise HTTPException(status_code=404, detail="通知不存在")
    return notification


@router.put("/{notification_id}/read", response_model=NotificationOut, summary="标记已读")
def mark_as_read(notification_id: int, db: Session = Depends(get_db)):
    notification = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notification:
        raise HTTPException(status_code=404, detail="通知不存在")
    notification.is_read = True
    db.add(notification)
    db.commit()
    db.refresh(notification)
    return notification
