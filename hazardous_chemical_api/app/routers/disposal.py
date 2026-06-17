from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.disposal import DisposalManifest, DisposalUnit, ManifestStatus
from app.schemas.disposal import DisposalRequestCreate, DisposalManifestOut, DisposalUnitCreate, DisposalUnitOut, DisposalStatusUpdate
from app.services.disposal_service import create_disposal_manifest, update_disposal_status, track_disposal

router = APIRouter(prefix="/disposal", tags=["废弃处置"])


@router.post("/units/", response_model=DisposalUnitOut, summary="注册处置单位")
def create_disposal_unit(data: DisposalUnitCreate, db: Session = Depends(get_db)):
    existing = db.query(DisposalUnit).filter(DisposalUnit.qualification_cert == data.qualification_cert).first()
    if existing:
        raise HTTPException(status_code=400, detail="该资质证书编号已存在")
    unit = DisposalUnit(
        name=data.name,
        qualification_cert=data.qualification_cert,
        cert_valid_until=data.cert_valid_until,
        disposal_categories=data.disposal_categories,
        address=data.address,
        district=data.district,
        longitude=data.longitude,
        latitude=data.latitude,
        contact_phone=data.contact_phone,
        capacity_remaining=data.capacity_remaining,
    )
    db.add(unit)
    db.commit()
    db.refresh(unit)
    return unit


@router.get("/units/", response_model=List[DisposalUnitOut], summary="处置单位列表")
def list_disposal_units(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    return db.query(DisposalUnit).filter(DisposalUnit.is_active == 1).offset(skip).limit(limit).all()


@router.post("/manifests/", response_model=DisposalManifestOut, summary="创建转移联单")
def create_manifest(data: DisposalRequestCreate, db: Session = Depends(get_db)):
    try:
        return create_disposal_manifest(db, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/manifests/", response_model=List[DisposalManifestOut], summary="转移联单列表")
def list_manifests(skip: int = 0, limit: int = 50, status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(DisposalManifest)
    if status:
        query = query.filter(DisposalManifest.status == ManifestStatus(status))
    return query.order_by(DisposalManifest.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/manifests/{manifest_id}", response_model=DisposalManifestOut, summary="转移联单详情(跟踪)")
def get_manifest(manifest_id: int, db: Session = Depends(get_db)):
    manifest = track_disposal(db, manifest_id)
    if not manifest:
        raise HTTPException(status_code=404, detail="转移联单不存在")
    return manifest


@router.put("/manifests/{manifest_id}/status", response_model=DisposalManifestOut, summary="更新处置状态")
def update_status(manifest_id: int, update: DisposalStatusUpdate, db: Session = Depends(get_db)):
    try:
        return update_disposal_status(db, manifest_id, update)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
