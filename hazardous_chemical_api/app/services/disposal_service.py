from datetime import datetime
from typing import Optional, List

from sqlalchemy.orm import Session

from app.models.disposal import DisposalUnit, DisposalManifest, ManifestStatus
from app.schemas.disposal import DisposalRequestCreate, DisposalStatusUpdate
from app.services.notification_service import push_notification, NotificationType


def create_disposal_manifest(db: Session, data: DisposalRequestCreate) -> DisposalManifest:
    unit = _match_disposal_unit(db, data.chemical_category, data.enterprise_id)
    if not unit:
        raise ValueError(f"未找到具备[{data.chemical_category}]处置资质的处置单位")

    manifest = DisposalManifest(
        enterprise_id=data.enterprise_id,
        disposal_unit_id=unit.id,
        chemical_name=data.chemical_name,
        chemical_category=data.chemical_category,
        quantity=data.quantity,
        unit=data.unit,
        waste_description=data.waste_description,
        status=ManifestStatus.PENDING,
    )
    db.add(manifest)
    db.commit()
    db.refresh(manifest)

    push_notification(
        db, data.enterprise_id, NotificationType.DISPOSAL_ASSIGNED,
        "废弃处置已分配",
        f"转移联单{manifest.manifest_no}已分配至{unit.name}",
        "disposal_manifest", manifest.id, "enterprise"
    )

    push_notification(
        db, None, NotificationType.DISPOSAL_ASSIGNED,
        "新增废弃处置任务",
        f"来自企业的转移联单{manifest.manifest_no}，化学品: {data.chemical_name}，数量: {data.quantity}{data.unit}",
        "disposal_manifest", manifest.id, "disposal_unit"
    )

    return manifest


def _match_disposal_unit(db: Session, chemical_category: str, enterprise_id: int) -> Optional[DisposalUnit]:
    now = datetime.utcnow()
    units = db.query(DisposalUnit).filter(
        DisposalUnit.is_active == 1,
        DisposalUnit.cert_valid_until > now,
    ).all()

    qualified = []
    for unit in units:
        if chemical_category in (unit.disposal_categories or []):
            qualified.append(unit)

    if not qualified:
        return None

    qualified.sort(key=lambda u: u.capacity_remaining or 0, reverse=True)
    return qualified[0]


def update_disposal_status(db: Session, manifest_id: int, update: DisposalStatusUpdate) -> DisposalManifest:
    manifest = db.query(DisposalManifest).filter(DisposalManifest.id == manifest_id).first()
    if not manifest:
        raise ValueError(f"转移联单不存在: {manifest_id}")

    new_status = ManifestStatus(update.status)
    manifest.status = new_status
    if update.notes:
        manifest.notes = update.notes

    now = datetime.utcnow()
    if new_status == ManifestStatus.IN_TRANSIT:
        manifest.dispatched_at = now
    elif new_status == ManifestStatus.RECEIVED:
        manifest.received_at = now
    elif new_status == ManifestStatus.PROCESSING:
        manifest.processing_started_at = now
    elif new_status == ManifestStatus.COMPLETED:
        manifest.completed_at = now
        if update.completion_cert:
            manifest.completion_cert = update.completion_cert

        push_notification(
            db, manifest.enterprise_id, NotificationType.DISPOSAL_COMPLETED,
            "废弃处置已完成",
            f"转移联单{manifest.manifest_no}处置完成",
            "disposal_manifest", manifest.id, "enterprise"
        )

    db.add(manifest)
    db.commit()
    db.refresh(manifest)

    push_notification(
        db, manifest.enterprise_id, NotificationType.DISPOSAL_STATUS_CHANGE,
        "处置状态更新",
        f"转移联单{manifest.manifest_no}状态变更为: {new_status.value}",
        "disposal_manifest", manifest.id, "enterprise"
    )

    return manifest


def track_disposal(db: Session, manifest_id: int) -> Optional[DisposalManifest]:
    return db.query(DisposalManifest).filter(DisposalManifest.id == manifest_id).first()
