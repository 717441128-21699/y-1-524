from datetime import datetime, timedelta
from typing import Optional, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.usage import MaterialRequest, Inventory, UsageRecord, RequestStatus
from app.schemas.usage import MaterialRequestCreate, SupervisorAction
from app.services.notification_service import push_notification, NotificationType

EXCESS_THRESHOLD_RATIO = 1.5
HISTORY_MONTHS = 6


def create_material_request(db: Session, data: MaterialRequestCreate) -> MaterialRequest:
    inventory = db.query(Inventory).filter(
        Inventory.enterprise_id == data.enterprise_id,
        Inventory.chemical_name == data.chemical_name,
    ).first()

    current_stock = inventory.quantity if inventory else 0

    avg_monthly = _calculate_avg_monthly_usage(db, data.enterprise_id, data.chemical_name)

    is_excessive = False
    excess_reason = None

    if avg_monthly and avg_monthly > 0:
        monthly_need = avg_monthly - current_stock
        if monthly_need < 0:
            monthly_need = 0

        if data.requested_quantity > monthly_need * EXCESS_THRESHOLD_RATIO:
            is_excessive = True
            excess_reason = (
                f"申请量{data.requested_quantity}{data.unit}超过历史月均{avg_monthly:.1f}{data.unit}的"
                f"{EXCESS_THRESHOLD_RATIO}倍(考虑当前库存{current_stock}{data.unit})"
            )
    elif current_stock > 0 and data.requested_quantity > current_stock * 2:
        is_excessive = True
        excess_reason = f"申请量{data.requested_quantity}{data.unit}远超当前库存{current_stock}{data.unit}"

    status = RequestStatus.SUPERVISOR_APPROVAL_REQUIRED if is_excessive else RequestStatus.AUTO_APPROVED

    request = MaterialRequest(
        enterprise_id=data.enterprise_id,
        chemical_name=data.chemical_name,
        requested_quantity=data.requested_quantity,
        unit=data.unit,
        purpose=data.purpose,
        historical_avg_monthly=avg_monthly,
        current_stock=current_stock,
        is_excessive=is_excessive,
        excess_reason=excess_reason,
        status=status,
    )

    db.add(request)
    db.commit()
    db.refresh(request)

    if is_excessive:
        push_notification(
            db, data.enterprise_id, NotificationType.MATERIAL_EXCESS,
            "领用超额预警",
            f"领用申请{request.request_no}触发超额预警: {excess_reason}，需主管审批",
            "material_request", request.id, "enterprise"
        )
    elif status == RequestStatus.AUTO_APPROVED:
        _fulfill_request(db, request, inventory)

    return request


def supervisor_review(db: Session, request_id: int, supervisor_id: int, action: SupervisorAction) -> MaterialRequest:
    request = db.query(MaterialRequest).filter(MaterialRequest.id == request_id).first()
    if not request:
        raise ValueError(f"领用申请不存在: {request_id}")
    if request.status != RequestStatus.SUPERVISOR_APPROVAL_REQUIRED:
        raise ValueError(f"领用申请状态不正确: {request.status}")

    request.supervisor_id = supervisor_id
    request.supervisor_comment = action.comment
    request.supervisor_action_at = datetime.utcnow()

    if action.approved:
        request.status = RequestStatus.SUPERVISOR_APPROVED
        inventory = db.query(Inventory).filter(
            Inventory.enterprise_id == request.enterprise_id,
            Inventory.chemical_name == request.chemical_name,
        ).first()
        _fulfill_request(db, request, inventory)
    else:
        request.status = RequestStatus.SUPERVISOR_REJECTED

    db.add(request)
    db.commit()
    db.refresh(request)
    return request


def _fulfill_request(db: Session, request: MaterialRequest, inventory: Optional[Inventory]):
    request.status = RequestStatus.FULFILLED
    request.fulfilled_at = datetime.utcnow()

    if inventory:
        inventory.quantity += request.requested_quantity
        inventory.updated_at = datetime.utcnow()
        db.add(inventory)
    else:
        inventory = Inventory(
            enterprise_id=request.enterprise_id,
            chemical_name=request.chemical_name,
            quantity=request.requested_quantity,
            unit=request.unit,
        )
        db.add(inventory)

    usage = UsageRecord(
        enterprise_id=request.enterprise_id,
        chemical_name=request.chemical_name,
        quantity=request.requested_quantity,
        unit=request.unit,
        usage_date=datetime.utcnow(),
    )
    db.add(usage)


def _calculate_avg_monthly_usage(db: Session, enterprise_id: int, chemical_name: str) -> Optional[float]:
    cutoff = datetime.utcnow() - timedelta(days=HISTORY_MONTHS * 30)
    result = db.query(func.avg(UsageRecord.quantity)).filter(
        UsageRecord.enterprise_id == enterprise_id,
        UsageRecord.chemical_name == chemical_name,
        UsageRecord.usage_date >= cutoff,
    ).scalar()
    return float(result) if result else None
