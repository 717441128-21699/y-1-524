from datetime import datetime
from typing import Optional, List

from sqlalchemy.orm import Session

from app.models.notification import Notification, NotificationType


def push_notification(
    db: Session,
    enterprise_id: Optional[int],
    notification_type: NotificationType,
    title: str,
    content: str,
    related_entity_type: Optional[str] = None,
    related_entity_id: Optional[int] = None,
    target_role: Optional[str] = None,
) -> Notification:
    notification = Notification(
        enterprise_id=enterprise_id,
        notification_type=notification_type,
        title=title,
        content=content,
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id,
        target_role=target_role,
        pushed_at=datetime.utcnow(),
        push_attempts=1,
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)
    return notification


def push_batch(
    db: Session,
    enterprise_ids: List[int],
    notification_type: NotificationType,
    title: str,
    content: str,
    related_entity_type: Optional[str] = None,
    related_entity_id: Optional[int] = None,
    target_role: Optional[str] = None,
) -> List[Notification]:
    notifications = []
    for eid in enterprise_ids:
        n = push_notification(
            db, eid, notification_type, title, content,
            related_entity_type, related_entity_id, target_role
        )
        notifications.append(n)
    return notifications
