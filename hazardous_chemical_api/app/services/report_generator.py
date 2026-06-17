from datetime import datetime, timedelta
from typing import Dict, Any, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.permit import Permit, PermitStatus, PermitApplication
from app.models.transport import TransportPlan, Waybill, TransportStatus
from app.models.monitoring import Alert, AlertStatus
from app.models.usage import MaterialRequest
from app.models.disposal import DisposalManifest, ManifestStatus
from app.models.report import DailyReport, IncidentRecord


def generate_daily_report(db: Session, report_date: Optional[datetime] = None) -> DailyReport:
    if report_date is None:
        report_date = datetime.utcnow()

    start = report_date.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)

    permits_issued = db.query(Permit).filter(
        Permit.issued_at >= start, Permit.issued_at < end,
        Permit.status == PermitStatus.APPROVED
    ).count()

    permits_rejected = db.query(PermitApplication).filter(
        PermitApplication.updated_at >= start, PermitApplication.updated_at < end,
        PermitApplication.status == PermitStatus.REJECTED
    ).count()

    total_transports = db.query(TransportPlan).filter(
        TransportPlan.created_at >= start, TransportPlan.created_at < end
    ).count()

    total_alerts = db.query(Alert).filter(
        Alert.created_at >= start, Alert.created_at < end
    ).count()

    alerts_resolved = db.query(Alert).filter(
        Alert.created_at >= start, Alert.created_at < end,
        Alert.status == AlertStatus.RESOLVED
    ).count()

    alerts_escalated = db.query(Alert).filter(
        Alert.created_at >= start, Alert.created_at < end,
        Alert.status == AlertStatus.ESCALATED
    ).count()

    avg_response = db.query(func.avg(
        func.strftime('%s', Alert.resolved_at) - func.strftime('%s', Alert.created_at)
    ) / 60.0).filter(
        Alert.created_at >= start, Alert.created_at < end,
        Alert.resolved_at.isnot(None)
    ).scalar() or 0.0

    disposal_completed = db.query(DisposalManifest).filter(
        DisposalManifest.completed_at >= start, DisposalManifest.completed_at < end,
        DisposalManifest.status == ManifestStatus.COMPLETED
    ).count()

    total_requests = db.query(MaterialRequest).filter(
        MaterialRequest.requested_at >= start, MaterialRequest.requested_at < end
    ).count()

    excess_count = db.query(MaterialRequest).filter(
        MaterialRequest.requested_at >= start, MaterialRequest.requested_at < end,
        MaterialRequest.is_excessive == True
    ).count()

    total_actions = permits_issued + total_transports + total_requests + disposal_completed
    compliant_actions = total_actions - permits_rejected - excess_count
    compliance_rate = round(compliant_actions / max(total_actions, 1) * 100, 2)

    district_stats = _build_district_stats(db, start, end)
    link_stats = _build_link_stats(permits_issued, permits_rejected, total_transports,
                                    total_alerts, total_requests, disposal_completed)

    summary = _generate_summary(
        permits_issued, permits_rejected, total_transports, total_alerts,
        alerts_resolved, alerts_escalated, avg_response, disposal_completed,
        total_requests, excess_count, compliance_rate
    )

    report = DailyReport(
        report_date=start,
        total_permits_issued=permits_issued,
        total_permits_rejected=permits_rejected,
        total_transports=total_transports,
        total_alerts=total_alerts,
        alerts_resolved=alerts_resolved,
        alerts_escalated=alerts_escalated,
        avg_response_time_minutes=round(avg_response, 2),
        total_disposal_completed=disposal_completed,
        total_material_requests=total_requests,
        material_excess_count=excess_count,
        compliance_rate=compliance_rate,
        district_statistics=district_stats,
        link_statistics=link_stats,
        summary=summary,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def _build_district_stats(db: Session, start: datetime, end: datetime) -> Dict[str, Any]:
    from app.models.enterprise import Enterprise

    enterprises = db.query(Enterprise).all()
    districts = {}
    for ent in enterprises:
        d = ent.district
        if d not in districts:
            districts[d] = {"permits": 0, "transports": 0, "alerts": 0, "disposals": 0}

    permit_apps = db.query(PermitApplication, Enterprise).join(
        Enterprise, PermitApplication.enterprise_id == Enterprise.id
    ).filter(PermitApplication.updated_at >= start, PermitApplication.updated_at < end).all()

    for app, ent in permit_apps:
        d = ent.district
        if d in districts and app.status == PermitStatus.APPROVED:
            districts[d]["permits"] += 1

    transport_plans = db.query(TransportPlan, Enterprise).join(
        Enterprise, TransportPlan.enterprise_id == Enterprise.id
    ).filter(TransportPlan.created_at >= start, TransportPlan.created_at < end).all()

    for plan, ent in transport_plans:
        d = ent.district
        if d in districts:
            districts[d]["transports"] += 1

    alerts = db.query(Alert).filter(Alert.created_at >= start, Alert.created_at < end).all()
    for alert in alerts:
        d = alert.district
        if d and d in districts:
            districts[d]["alerts"] += 1

    disposals = db.query(DisposalManifest, Enterprise).join(
        Enterprise, DisposalManifest.enterprise_id == Enterprise.id
    ).filter(DisposalManifest.completed_at >= start, DisposalManifest.completed_at < end).all()

    for disp, ent in disposals:
        d = ent.district
        if d in districts:
            districts[d]["disposals"] += 1

    return districts


def _build_link_stats(permits, rejections, transports, alerts, requests, disposals) -> Dict[str, Any]:
    return {
        "production": {"permits_issued": permits, "permits_rejected": rejections},
        "transportation": {"total_plans": transports, "alerts_generated": alerts},
        "usage": {"total_requests": requests},
        "disposal": {"completed": disposals},
    }


def _generate_summary(permits, rejections, transports, alerts,
                       resolved, escalated, avg_resp, disposals,
                       requests, excess, compliance) -> str:
    lines = [
        f"本日安全生产许可发放{permits}份，驳回{rejections}份。",
        f"运输计划{transports}项，产生告警{alerts}条（已处理{resolved}条，升级{escalated}条），平均响应时间{avg_resp:.1f}分钟。",
        f"领用申请{requests}项，其中超额预警{excess}项。",
        f"废弃处置完成{disposals}项。",
        f"全链条合规率{compliance:.1f}%。",
    ]
    return "".join(lines)


def export_report_to_excel(report: DailyReport, filepath: str) -> str:
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "全链条安全分析报告"

    ws.append(["城市危化品全链条安全分析日报"])
    ws.append([f"报告日期: {report.report_date.strftime('%Y-%m-%d')}"])
    ws.append([])
    ws.append(["指标项", "数值"])
    ws.append(["安全许可发放数", report.total_permits_issued])
    ws.append(["安全许可驳回数", report.total_permits_rejected])
    ws.append(["运输计划数", report.total_transports])
    ws.append(["告警总数", report.total_alerts])
    ws.append(["告警已处理数", report.alerts_resolved])
    ws.append(["告警升级数", report.alerts_escalated])
    ws.append(["平均响应时间(分钟)", report.avg_response_time_minutes])
    ws.append(["废弃处置完成数", report.total_disposal_completed])
    ws.append(["领用申请数", report.total_material_requests])
    ws.append(["超额预警数", report.material_excess_count])
    ws.append(["合规率(%)", report.compliance_rate])
    ws.append([])
    ws.append(["摘要", report.summary])

    if report.district_statistics:
        ws.append([])
        ws.append(["区域统计"])
        ws.append(["区域", "许可数", "运输数", "告警数", "处置数"])
        for district, stats in report.district_statistics.items():
            ws.append([district, stats.get("permits", 0), stats.get("transports", 0),
                       stats.get("alerts", 0), stats.get("disposals", 0)])

    if report.link_statistics:
        ws.append([])
        ws.append(["环节统计"])
        for link, stats in report.link_statistics.items():
            ws.append([link])
            for k, v in stats.items():
                ws.append(["", k, v])

    wb.save(filepath)
    return filepath
