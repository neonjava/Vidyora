"""APScheduler midnight background jobs: overdue fines, 48h hold expiration & due email reminders."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import ScheduledJobRun, SessionLocal, User
from backend.services.circulation import expire_stale_holds_service, sweep_overdues_service
from backend.services.operations import dispatch_email_reminders

settings = get_settings()
_scheduler: Optional[BackgroundScheduler] = None


def run_nightly_maintenance_job(
    db: Optional[Session] = None,
    trigger_type: str = "CRON_MIDNIGHT",
    actor: Optional[User] = None,
) -> Dict[str, Any]:
    """Execute overdue sweep, 48h reservation hold expiration, and email reminders."""
    own_session = db is None
    session = db or SessionLocal()
    try:
        sweep_res = sweep_overdues_service(session, actor=actor)
        hold_res = expire_stale_holds_service(session, actor=actor)
        rem_res = dispatch_email_reminders(session, actor=actor)

        summary = (
            f"Overdues flagged: {sweep_res['newly_flagged']} (total overdue {sweep_res['total_overdue']}); "
            f"Expired holds: {hold_res['holds_expired']}; "
            f"Email reminders sent: {rem_res['sent_count']}."
        )
        run_row = ScheduledJobRun(
            job_name="nightly_library_maintenance",
            trigger_type=trigger_type,
            overdues_flagged=int(sweep_res["newly_flagged"]),
            holds_expired=int(hold_res["holds_expired"]),
            reminders_sent=int(rem_res["sent_count"]),
            summary=summary,
        )
        session.add(run_row)
        session.commit()
        session.refresh(run_row)
        return {
            "success": True,
            "job_id": run_row.id,
            "trigger_type": trigger_type,
            "overdues_flagged": run_row.overdues_flagged,
            "total_overdue": sweep_res["total_overdue"],
            "holds_expired": run_row.holds_expired,
            "reminders_sent": run_row.reminders_sent,
            "summary": summary,
            "ran_at": run_row.ran_at.isoformat(),
        }
    finally:
        if own_session:
            session.close()


def start_scheduler() -> None:
    """Start APScheduler with midnight cron trigger for automated maintenance."""
    global _scheduler
    if not settings.scheduler_enabled:
        return
    if _scheduler is not None and _scheduler.running:
        return
    _scheduler = BackgroundScheduler(timezone=timezone.utc)
    _scheduler.add_job(
        run_nightly_maintenance_job,
        trigger=CronTrigger(hour=0, minute=0, timezone=timezone.utc),
        id="nightly_library_maintenance",
        replace_existing=True,
        kwargs={"trigger_type": "CRON_MIDNIGHT"},
    )
    _scheduler.start()


def stop_scheduler() -> None:
    """Gracefully shut down APScheduler on application exit."""
    global _scheduler
    if _scheduler is not None:
        try:
            if _scheduler.running:
                _scheduler.shutdown(wait=False)
        finally:
            _scheduler = None


def get_scheduler_status(db: Session) -> Dict[str, Any]:
    """Return scheduler runtime info, cron expression, and recent execution logs."""
    next_run = None
    running = bool(_scheduler is not None and _scheduler.running)
    if running and _scheduler is not None:
        job = _scheduler.get_job("nightly_library_maintenance")
        if job and job.next_run_time:
            next_run = job.next_run_time.isoformat()

    runs = db.query(ScheduledJobRun).order_by(ScheduledJobRun.id.desc()).limit(10).all()
    return {
        "scheduler_running": running,
        "cron_schedule": "0 0 * * * (Every Midnight UTC)",
        "hold_expiry_hours": settings.hold_expiry_hours,
        "next_run_time": next_run,
        "recent_runs": [
            {
                "id": r.id,
                "job_name": r.job_name,
                "trigger_type": r.trigger_type,
                "overdues_flagged": r.overdues_flagged,
                "holds_expired": r.holds_expired,
                "reminders_sent": r.reminders_sent,
                "summary": r.summary,
                "ran_at": r.ran_at.isoformat(),
            }
            for r in runs
        ],
    }
