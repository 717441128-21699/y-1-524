from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.usage import MaterialRequest, Inventory, RequestStatus
from app.schemas.usage import MaterialRequestCreate, MaterialRequestOut, SupervisorAction, InventoryCreate, InventoryOut
from app.services.usage_service import create_material_request, supervisor_review

router = APIRouter(prefix="/usage", tags=["使用管理"])


@router.post("/requests/", response_model=MaterialRequestOut, summary="提交领用申请")
def create_request(data: MaterialRequestCreate, db: Session = Depends(get_db)):
    request = create_material_request(db, data)
    return request


@router.get("/requests/", response_model=List[MaterialRequestOut], summary="领用申请列表")
def list_requests(skip: int = 0, limit: int = 50, status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(MaterialRequest)
    if status:
        query = query.filter(MaterialRequest.status == RequestStatus(status))
    return query.order_by(MaterialRequest.requested_at.desc()).offset(skip).limit(limit).all()


@router.get("/requests/{request_id}", response_model=MaterialRequestOut, summary="领用申请详情")
def get_request(request_id: int, db: Session = Depends(get_db)):
    request = db.query(MaterialRequest).filter(MaterialRequest.id == request_id).first()
    if not request:
        raise HTTPException(status_code=404, detail="领用申请不存在")
    return request


@router.post("/requests/{request_id}/supervisor-review", response_model=MaterialRequestOut, summary="主管审批超额领用")
def review_request(request_id: int, supervisor_id: int, action: SupervisorAction, db: Session = Depends(get_db)):
    try:
        return supervisor_review(db, request_id, supervisor_id, action)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/inventories/", response_model=InventoryOut, summary="创建库存记录")
def create_inventory(data: InventoryCreate, db: Session = Depends(get_db)):
    existing = db.query(Inventory).filter(
        Inventory.enterprise_id == data.enterprise_id,
        Inventory.chemical_name == data.chemical_name,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="该企业此化学品库存记录已存在")
    inventory = Inventory(**data.model_dump())
    db.add(inventory)
    db.commit()
    db.refresh(inventory)
    return inventory


@router.get("/inventories/", response_model=List[InventoryOut], summary="库存列表")
def list_inventories(enterprise_id: Optional[int] = None, skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    query = db.query(Inventory)
    if enterprise_id:
        query = query.filter(Inventory.enterprise_id == enterprise_id)
    return query.offset(skip).limit(limit).all()
