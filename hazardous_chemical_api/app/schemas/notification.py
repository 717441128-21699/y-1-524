from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel


class NotificationOut(BaseModel):
    id: int
    notification_no: str
    enterprise_id: Optional[int]
    notification_type: str
    title: str
    content: str
    related_entity_type: Optional[str]
    related_entity_id: Optional[int]
    target_role: Optional[str]
    is_read: bool
    push_attempts: int
    pushed_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationQuery(BaseModel):
    enterprise_id: Optional[int] = None
    notification_type: Optional[str] = None
    is_read: Optional[bool] = None
    skip: int = 0
    limit: int = 50
