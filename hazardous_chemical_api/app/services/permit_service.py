import math
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.models.permit import PermitApplication, ApprovalRecord, ApprovalDepartment, ApprovalStatus, PermitStatus, Permit, RiskLevel
from app.schemas.permit import PermitApplicationCreate, RiskAssessmentResult, ApprovalAction
from app.services.risk_calculator import calculate_risk_level
from app.services.notification_service import push_notification, NotificationType
from app.config import settings


def submit_application(db: Session, data: PermitApplicationCreate) -> PermitApplication:
    application = PermitApplication(
        enterprise_id=data.enterprise_id,
        chemical_name=data.chemical_name,
        chemical_category=data.chemical_category,
        annual_production_capacity=data.annual_production_capacity,
        process_description=data.process_description,
    )

    process_score = _assess_process_safety(data.process_description, data.annual_production_capacity)

    from app.models.enterprise import Enterprise
    enterprise = db.query(Enterprise).filter(Enterprise.id == data.enterprise_id).first()
    ent_lng = enterprise.longitude if enterprise else 0
    ent_lat = enterprise.latitude if enterprise else 0

    risk_result = calculate_risk_level(db, process_score, ent_lng, ent_lat)

    application.safety_assessment_score = risk_result["safety_assessment_score"]
    application.nearby_sensitive_points = risk_result["nearby_sensitive_points"]
    application.risk_level = RiskLevel(risk_result["risk_level"])
    application.recommended_conditions = risk_result["recommended_conditions"]
    application.status = PermitStatus.UNDER_REVIEW
    application.submitted_at = datetime.utcnow()

    db.add(application)
    db.commit()
    db.refresh(application)

    _create_approval_records(db, application)

    return application


def _assess_process_safety(process_description: str, capacity: float) -> float:
    score = 100.0
    high_risk_keywords = ["高温", "高压", "深冷", "聚合", "氧化", "硝化", "氯化"]
    for kw in high_risk_keywords:
        if kw in process_description:
            score -= 8

    if capacity > 10000:
        score -= 10
    elif capacity > 5000:
        score -= 5

    return max(score, 10)


def _create_approval_records(db: Session, application: PermitApplication):
    deadline = datetime.utcnow()
    for dept in ApprovalDepartment:
        deadline_hours = settings.APPROVAL_TIMEOUT_HOURS
        record = ApprovalRecord(
            application_id=application.id,
            department=dept,
            status=ApprovalStatus.PENDING,
            deadline=_add_hours(deadline, deadline_hours),
        )
        db.add(record)
    db.commit()


def _add_hours(dt: datetime, hours: int) -> datetime:
    from datetime import timedelta
    return dt + timedelta(hours=hours)


def approve_by_department(db: Session, application_id: int, action: ApprovalAction) -> ApprovalRecord:
    record = db.query(ApprovalRecord).filter(
        ApprovalRecord.application_id == application_id,
        ApprovalRecord.department == ApprovalDepartment(action.department),
        ApprovalRecord.status == ApprovalStatus.PENDING,
    ).first()

    if not record:
        raise ValueError(f"未找到待审批记录: application_id={application_id}, department={action.department}")

    record.approver_name = action.approver_name
    record.status = ApprovalStatus.APPROVED if action.status == "approved" else ApprovalStatus.REJECTED
    record.comment = action.comment
    record.approved_at = datetime.utcnow()
    db.add(record)

    application = db.query(PermitApplication).filter(PermitApplication.id == application_id).first()

    if record.status == ApprovalStatus.REJECTED:
        application.status = PermitStatus.REJECTED
        application.reject_reason = action.comment or f"{action.department}部门审批驳回"
        db.add(application)
        db.commit()
        db.refresh(record)

        push_notification(
            db, application.enterprise_id, NotificationType.PERMIT_REJECTED,
            "许可申请被驳回",
            f"您的许可申请({application.application_no})已被{action.department}部门驳回，原因: {action.comment or '无'}",
            "permit_application", application.id, "enterprise"
        )
        return record

    all_records = db.query(ApprovalRecord).filter(
        ApprovalRecord.application_id == application_id
    ).all()
    all_approved = all(r.status == ApprovalStatus.APPROVED for r in all_records)

    if all_approved:
        permit = _issue_permit(db, application)
        push_notification(
            db, application.enterprise_id, NotificationType.PERMIT_APPROVED,
            "许可申请已通过",
            f"您的许可申请({application.application_no})已通过全部审批，许可证号: {permit.permit_no}",
            "permit", permit.id, "enterprise"
        )

    db.commit()
    db.refresh(record)
    return record


def _issue_permit(db: Session, application: PermitApplication) -> Permit:
    from datetime import timedelta
    permit = Permit(
        application_id=application.id,
        enterprise_id=application.enterprise_id,
        chemical_name=application.chemical_name,
        risk_level=application.risk_level,
        conditions=application.recommended_conditions,
        valid_from=datetime.utcnow(),
        valid_until=datetime.utcnow() + timedelta(days=365),
    )
    db.add(permit)
    application.status = PermitStatus.APPROVED
    db.add(application)
    db.commit()
    db.refresh(permit)
    return permit


def check_approval_timeouts(db: Session):
    now = datetime.utcnow()
    pending_records = db.query(ApprovalRecord).filter(
        ApprovalRecord.status == ApprovalStatus.PENDING,
        ApprovalRecord.deadline < now,
    ).all()

    for record in pending_records:
        record.reminded_count += 1
        record.last_reminded_at = now
        db.add(record)

        application = db.query(PermitApplication).filter(
            PermitApplication.id == record.application_id
        ).first()

        push_notification(
            db, None, NotificationType.APPROVAL_REMINDER,
            "审批超时催办",
            f"许可申请{application.application_no}的{record.department.value}部门审批已超时，请尽快处理",
            "permit_application", application.id, record.department.value
        )

    db.commit()
    return len(pending_records)
