from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.enterprise import Enterprise, SensitivePoint, EnterpriseType
from app.schemas.enterprise import EnterpriseCreate, EnterpriseOut, SensitivePointCreate, SensitivePointOut

router = APIRouter(prefix="/enterprises", tags=["企业管理"])


@router.post("/", response_model=EnterpriseOut, summary="创建企业")
def create_enterprise(data: EnterpriseCreate, db: Session = Depends(get_db)):
    existing = db.query(Enterprise).filter(Enterprise.unified_social_credit == data.unified_social_credit).first()
    if existing:
        raise HTTPException(status_code=400, detail="该统一社会信用代码已存在")
    enterprise = Enterprise(**data.model_dump())
    db.add(enterprise)
    db.commit()
    db.refresh(enterprise)
    return enterprise


@router.get("/", response_model=List[EnterpriseOut], summary="企业列表")
def list_enterprises(skip: int = 0, limit: int = 50, enterprise_type: str = None, db: Session = Depends(get_db)):
    query = db.query(Enterprise)
    if enterprise_type:
        query = query.filter(Enterprise.enterprise_type == EnterpriseType(enterprise_type))
    return query.offset(skip).limit(limit).all()


@router.get("/{enterprise_id}", response_model=EnterpriseOut, summary="企业详情")
def get_enterprise(enterprise_id: int, db: Session = Depends(get_db)):
    enterprise = db.query(Enterprise).filter(Enterprise.id == enterprise_id).first()
    if not enterprise:
        raise HTTPException(status_code=404, detail="企业不存在")
    return enterprise


@router.post("/sensitive-points/", response_model=SensitivePointOut, summary="创建敏感点")
def create_sensitive_point(data: SensitivePointCreate, db: Session = Depends(get_db)):
    point = SensitivePoint(**data.model_dump())
    db.add(point)
    db.commit()
    db.refresh(point)
    return point


@router.get("/sensitive-points/", response_model=List[SensitivePointOut], summary="敏感点列表")
def list_sensitive_points(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(SensitivePoint).offset(skip).limit(limit).all()
