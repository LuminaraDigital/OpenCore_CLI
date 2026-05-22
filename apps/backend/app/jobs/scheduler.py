"""APScheduler cron jobs for Luminara Desktop."""

from __future__ import annotations

import logging
import os
from typing import Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

logger = logging.getLogger(__name__)

_scheduler: Optional[BackgroundScheduler] = None


def get_scheduler() -> BackgroundScheduler:
    global _scheduler
    if _scheduler is None:
        _scheduler = BackgroundScheduler(timezone="UTC")
    return _scheduler


def _with_db(fn):
    def wrapper():
        from app.db.session import session_scope

        with session_scope() as db:
            fn(db)

    return wrapper


@_with_db
def job_morning_briefing(db) -> None:
    from app.services.intelligence_service import IntelligenceService
    from services import business_dna_service as dna_svc

    logger.info("Running morning briefing job")
    for profile in dna_svc.list_profiles() or []:
        try:
            IntelligenceService(db).morning_briefing(profile.profile_id)
        except Exception as exc:
            logger.warning("Morning briefing failed for %s: %s", profile.profile_id, exc)


@_with_db
def job_weekly_intelligence(db) -> None:
    from app.services.intelligence_service import IntelligenceService

    logger.info("Running weekly intelligence job")
    IntelligenceService(db).run_weekly()


@_with_db
def job_connector_sync(db) -> None:
    from app.services.connectors_service import ConnectorsService

    logger.info("Running connector sync job")
    ConnectorsService(db).sync_all()


@_with_db
def job_lead_pipeline_refresh(db) -> None:
    from app.db import repositories as repo
    from services import business_dna_service as dna_svc

    logger.info("Refreshing lead pipeline metadata")
    for profile in dna_svc.list_profiles():
        repo.pipeline_summary(db, profile_id=profile.profile_id)


@_with_db
def job_weekly_qa_audit(db) -> None:
    from services.qa.audit_scheduler import AuditScheduler

    logger.info("Running weekly QA audit")
    AuditScheduler().run_weekly_audit(db)


@_with_db
def job_gmail_reply_watch(db) -> None:
    from app.services.leads_service import LeadsService
    from services import business_dna_service as dna_svc

    logger.info("Polling Gmail for outreach replies")
    for profile in dna_svc.list_profiles() or []:
        try:
            LeadsService(db).poll_gmail_replies(profile.profile_id)
        except Exception as exc:
            logger.warning(
                "Gmail reply watch failed for %s: %s", profile.profile_id, exc
            )


@_with_db
def job_embedding_maintenance(db) -> None:
    from app.services.business_dna_api import BusinessDnaApiService
    from services import business_dna_service as dna_svc

    logger.info("Re-embedding stale Business DNA profiles")
    for profile in dna_svc.list_profiles():
        try:
            BusinessDnaApiService(db).ingest_memory(profile.profile_id)
        except Exception as exc:
            logger.warning("Ingest failed for %s: %s", profile.profile_id, exc)


def job_heartbeat_sync() -> None:
    """Register HEARTBEAT.md tasks into the Hermes cron job store."""
    from hermes_cli.luminara_cron import sync_luminara_heartbeat_jobs

    sync_luminara_heartbeat_jobs()


def job_ghost_revenue_weekly() -> None:
    """Weekly Ghost MRR/churn → Telegram (same as cron script)."""
    try:
        from services.ghost_cms.monetisation import run_weekly_revenue_report

        send = os.environ.get("GHOST_REVENUE_SEND_TELEGRAM", "1").strip().lower() in (
            "1",
            "true",
            "yes",
        )
        result = run_weekly_revenue_report(send_telegram=send, write_memory=True)
        logger.info(
            "Ghost weekly revenue: MRR $%s telegram=%s",
            result.get("metrics", {}).get("mrr_aud"),
            result.get("telegram", {}).get("sent"),
        )
    except Exception as exc:
        logger.warning("Ghost revenue weekly job failed: %s", exc)


def job_ghost_webhook_queue() -> None:
    """Mark pending Ghost follow-up queue rows processed (safety net)."""
    try:
        from services.ghost_cms.member_intelligence import process_pending_queue

        stats = process_pending_queue(max_items=20)
        if stats.get("processed"):
            logger.info("Ghost webhook queue drained: %s", stats)
    except Exception as exc:
        logger.debug("Ghost webhook queue job skipped: %s", exc)


def job_cron_tick() -> None:
    """Run due Hermes cron jobs (HEARTBEAT + agent tasks)."""
    try:
        from cron.scheduler import tick as cron_tick

        ran = cron_tick(verbose=False, adapters=None, loop=None)
        if ran:
            logger.info("Cron tick executed %s job(s)", ran)
    except Exception as exc:
        logger.warning("Cron tick failed: %s", exc)


def register_jobs() -> BackgroundScheduler:
    sched = get_scheduler()
    if sched.running:
        return sched

    briefing_tz = os.environ.get("LUMINARA_BRIEFING_TZ", "Australia/Melbourne")
    briefing_hour = int(os.environ.get("LUMINARA_BRIEFING_HOUR", "8"))
    sched.add_job(
        job_morning_briefing,
        CronTrigger(hour=briefing_hour, minute=0, timezone=briefing_tz),
        id="morning_briefing",
        replace_existing=True,
    )
    sched.add_job(
        job_weekly_intelligence,
        CronTrigger(day_of_week="mon", hour=7, minute=0),
        id="weekly_intelligence",
        replace_existing=True,
    )
    sched.add_job(
        job_connector_sync,
        IntervalTrigger(hours=6),
        id="connector_sync",
        replace_existing=True,
    )
    sched.add_job(
        job_lead_pipeline_refresh,
        IntervalTrigger(hours=24),
        id="lead_pipeline_refresh",
        replace_existing=True,
    )
    gmail_m = int(os.environ.get("LUMINARA_GMAIL_REPLY_INTERVAL_MIN", "10"))
    sched.add_job(
        job_gmail_reply_watch,
        IntervalTrigger(minutes=max(gmail_m, 5)),
        id="gmail_reply_watch",
        replace_existing=True,
    )
    sched.add_job(
        job_embedding_maintenance,
        CronTrigger(day_of_week="sun", hour=2, minute=0),
        id="embedding_maintenance",
        replace_existing=True,
    )
    qa_tz = os.environ.get("LUMINARA_QA_TZ", "Australia/Melbourne")
    sched.add_job(
        job_weekly_qa_audit,
        CronTrigger(day_of_week="sun", hour=6, minute=0, timezone=qa_tz),
        id="weekly_qa_audit",
        replace_existing=True,
    )
    sched.add_job(
        job_heartbeat_sync,
        IntervalTrigger(minutes=15),
        id="heartbeat_sync",
        replace_existing=True,
    )
    sched.add_job(
        job_cron_tick,
        IntervalTrigger(seconds=60),
        id="hermes_cron_tick",
        replace_existing=True,
    )
    sched.add_job(
        job_ghost_webhook_queue,
        IntervalTrigger(minutes=10),
        id="ghost_webhook_queue",
        replace_existing=True,
    )
    revenue_tz = os.environ.get("LUMINARA_GHOST_REVENUE_TZ", "Australia/Melbourne")
    revenue_dow = os.environ.get("LUMINARA_GHOST_REVENUE_DOW", "mon")
    revenue_hour = int(os.environ.get("LUMINARA_GHOST_REVENUE_HOUR", "8"))
    sched.add_job(
        job_ghost_revenue_weekly,
        CronTrigger(day_of_week=revenue_dow, hour=revenue_hour, minute=0, timezone=revenue_tz),
        id="ghost_revenue_weekly",
        replace_existing=True,
    )
    sched.start()
    logger.info("APScheduler started with %d jobs", len(sched.get_jobs()))
    return sched


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
    _scheduler = None
