from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger

from app.database import SessionLocal
from app.services.permit_service import check_approval_timeouts
from app.services.report_generator import generate_daily_report
from app.services.alert_dispatcher import check_escalation
from app.models.monitoring import Alert, AlertStatus
from app.config import settings

scheduler = BackgroundScheduler()


def _approval_timeout_job():
    db = SessionLocal()
    try:
        count = check_approval_timeouts(db)
        if count > 0:
            print(f"[定时任务] 审批超时催办: 已催办{count}条")
    finally:
        db.close()


def _alert_escalation_job():
    db = SessionLocal()
    try:
        pending_alerts = db.query(Alert).filter(
            Alert.status.in_([AlertStatus.DISPATCHED, AlertStatus.HANDLING])
        ).all()
        escalated = 0
        for alert in pending_alerts:
            result = check_escalation(db, alert.id)
            if result and result.status == AlertStatus.ESCALATED:
                escalated += 1
        if escalated > 0:
            print(f"[定时任务] 告警升级检查: {escalated}条告警已升级")
    finally:
        db.close()


def _daily_report_job():
    db = SessionLocal()
    try:
        report = generate_daily_report(db)
        print(f"[定时任务] 日报已生成: {report.report_no}")
    finally:
        db.close()


def start_scheduler():
    scheduler.add_job(
        _approval_timeout_job,
        trigger=IntervalTrigger(minutes=30),
        id="approval_timeout",
        name="审批超时催办",
        replace_existing=True,
    )

    scheduler.add_job(
        _alert_escalation_job,
        trigger=IntervalTrigger(minutes=settings.ALERT_ESCALATION_MINUTES),
        id="alert_escalation",
        name="告警升级检查",
        replace_existing=True,
    )

    scheduler.add_job(
        _daily_report_job,
        trigger=CronTrigger(hour=settings.REPORT_HOUR, minute=settings.REPORT_MINUTE),
        id="daily_report",
        name="每日安全分析报告",
        replace_existing=True,
    )

    scheduler.start()
    print("[调度器] 已启动: 审批催办(30分钟), 告警升级检查(30分钟), 每日报告(23:59)")
