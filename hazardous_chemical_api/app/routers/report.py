import os
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.report import DailyReport
from app.schemas.report import DailyReportOut, ReportQuery
from app.services.report_generator import generate_daily_report, export_report_to_excel

router = APIRouter(prefix="/reports", tags=["日报统计"])


@router.post("/generate", response_model=DailyReportOut, summary="生成日报")
def generate_report(report_date: Optional[str] = None, db: Session = Depends(get_db)):
    date = None
    if report_date:
        try:
            date = datetime.strptime(report_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(status_code=400, detail="日期格式错误，应为YYYY-MM-DD")
    report = generate_daily_report(db, date)
    return report


@router.get("/", response_model=List[DailyReportOut], summary="日报列表")
def list_reports(skip: int = 0, limit: int = 30, db: Session = Depends(get_db)):
    return db.query(DailyReport).order_by(DailyReport.report_date.desc()).offset(skip).limit(limit).all()


@router.get("/{report_id}", response_model=DailyReportOut, summary="日报详情")
def get_report(report_id: int, db: Session = Depends(get_db)):
    report = db.query(DailyReport).filter(DailyReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="日报不存在")
    return report


@router.get("/{report_id}/export", summary="导出Excel")
def export_report(report_id: int, db: Session = Depends(get_db)):
    report = db.query(DailyReport).filter(DailyReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="日报不存在")

    export_dir = os.path.join(os.path.dirname(__file__), "..", "..", "exports")
    os.makedirs(export_dir, exist_ok=True)
    filepath = os.path.join(export_dir, f"report_{report.report_date.strftime('%Y%m%d')}.xlsx")
    export_report_to_excel(report, filepath)

    return FileResponse(
        path=filepath,
        filename=f"危化品安全日报_{report.report_date.strftime('%Y%m%d')}.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
