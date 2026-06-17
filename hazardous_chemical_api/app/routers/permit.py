from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.permit import PermitApplication, ApprovalRecord, Permit, PermitStatus
from app.schemas.permit import PermitApplicationCreate, PermitApplicationOut, ApprovalAction, ApprovalRecordOut, PermitOut
from app.services.permit_service import submit_application, approve_by_department, check_approval_timeouts

router = APIRouter(prefix="/permits", tags=["生产许可"])


@router.post("/applications/", response_model=PermitApplicationOut, summary="提交许可申请")
def create_application(data: PermitApplicationCreate, db: Session = Depends(get_db)):
    application = submit_application(db, data)
    return application


@router.get("/applications/", response_model=List[PermitApplicationOut], summary="许可申请列表")
def list_applications(skip: int = 0, limit: int = 50, status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(PermitApplication)
    if status:
        query = query.filter(PermitApplication.status == PermitStatus(status))
    return query.order_by(PermitApplication.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/applications/{application_id}", response_model=PermitApplicationOut, summary="许可申请详情")
def get_application(application_id: int, db: Session = Depends(get_db)):
    application = db.query(PermitApplication).filter(PermitApplication.id == application_id).first()
    if not application:
        raise HTTPException(status_code=404, detail="许可申请不存在")
    return application


@router.post("/applications/{application_id}/approve", response_model=ApprovalRecordOut, summary="部门审批")
def approve_application(application_id: int, action: ApprovalAction, db: Session = Depends(get_db)):
    try:
        record = approve_by_department(db, application_id, action)
        return record
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/applications/{application_id}/approvals", response_model=List[ApprovalRecordOut], summary="审批记录")
def list_approval_records(application_id: int, db: Session = Depends(get_db)):
    return db.query(ApprovalRecord).filter(ApprovalRecord.application_id == application_id).all()


@router.post("/timeout-check", summary="检查审批超时并催办")
def trigger_timeout_check(db: Session = Depends(get_db)):
    count = check_approval_timeouts(db)
    return {"reminded_count": count, "message": f"已催办{count}条超时审批"}


@router.get("/licenses/", response_model=List[PermitOut], summary="许可证列表")
def list_permits(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    return db.query(Permit).order_by(Permit.issued_at.desc()).offset(skip).limit(limit).all()


@router.get("/licenses/{permit_id}", response_model=PermitOut, summary="许可证详情")
def get_permit(permit_id: int, db: Session = Depends(get_db)):
    permit = db.query(Permit).filter(Permit.id == permit_id).first()
    if not permit:
        raise HTTPException(status_code=404, detail="许可证不存在")
    return permit
