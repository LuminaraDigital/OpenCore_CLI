"""
Register Luminara Desktop cron jobs in the Hermes cron store.

Job ``luminara_weekly_intel`` runs every Monday at 07:00 (local timezone of the
cron scheduler) and POSTs to the desktop FastAPI intelligence endpoint.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

JOB_ID = "luminara_weekly_intel"
JOB_NAME = "Luminara weekly marketing intelligence"
SCHEDULE_CRON = "0 7 * * 1"


def _script_path() -> str:
    root = Path(__file__).resolve().parent.parent
    return str((root / "scripts" / "luminara_weekly_intel.py").resolve())


def _find_weekly_intel_job():
    from cron.jobs import list_jobs, resolve_job_ref

    by_name = resolve_job_ref(JOB_NAME)
    if by_name:
        return by_name
    for job in list_jobs(include_disabled=True):
        script = (job.get("script") or "").replace("\\", "/")
        if script.endswith("scripts/luminara_weekly_intel.py"):
            return job
    return None


def ensure_luminara_weekly_intel_job(*, force: bool = False) -> dict:
    """
    Create or update the weekly intelligence cron job.

    Uses ``no_agent=True`` so the script POST runs without an LLM turn.
    """
    from cron.jobs import create_job, update_job

    existing = _find_weekly_intel_job()
    script = _script_path()

    if existing and not force:
        logger.debug("Luminara weekly intel cron job already registered: %s", existing.get("id"))
        return existing

    updates = {
        "schedule": SCHEDULE_CRON,
        "name": JOB_NAME,
        "script": script,
        "no_agent": True,
        "deliver": ["local"],
        "enabled": True,
    }

    if existing:
        updated = update_job(existing["id"], updates)
        return updated or existing

    return create_job(
        prompt="POST weekly intelligence to Luminara desktop API",
        schedule=SCHEDULE_CRON,
        name=JOB_NAME,
        script=script,
        no_agent=True,
        deliver=["local"],
        repeat=None,
    )


def ensure_luminara_sequence_followups_job(*, force: bool = False) -> dict:
    """Daily 09:00 — queue day-3+ sequence follow-ups as approvals."""
    from cron.jobs import create_job, list_jobs, update_job

    script = str((Path(__file__).resolve().parent.parent / "scripts" / "luminara_sequence_followups.py"))
    name = "Luminara sequence follow-ups"
    existing = None
    for job in list_jobs(include_disabled=True):
        if (job.get("script") or "").replace("\\", "/").endswith(
            "scripts/luminara_sequence_followups.py"
        ):
            existing = job
            break
    updates = {
        "schedule": "0 9 * * *",
        "name": name,
        "script": script,
        "no_agent": True,
        "deliver": ["local"],
        "enabled": True,
    }
    if existing and not force:
        return existing
    if existing:
        return update_job(existing["id"], updates) or existing
    return create_job(
        prompt="Queue due cold-email sequence follow-ups",
        schedule="0 9 * * *",
        name=name,
        script=script,
        no_agent=True,
        deliver=["local"],
    )


def ensure_luminara_morning_briefing_job(*, force: bool = False) -> dict:
    """Daily 08:00 — morning briefing (action queue + memory + follow-ups)."""
    from cron.jobs import create_job, list_jobs, update_job

    script = str(
        (Path(__file__).resolve().parent.parent / "scripts" / "luminara_morning_briefing.py")
    )
    name = "Luminara morning briefing"
    existing = None
    for job in list_jobs(include_disabled=True):
        if (job.get("script") or "").replace("\\", "/").endswith(
            "scripts/luminara_morning_briefing.py"
        ):
            existing = job
            break
    schedule = os.environ.get("LUMINARA_BRIEFING_CRON", "0 8 * * *")
    updates = {
        "schedule": schedule,
        "name": name,
        "script": script,
        "no_agent": True,
        "deliver": ["local"],
        "enabled": True,
    }
    if existing and not force:
        return existing
    if existing:
        return update_job(existing["id"], updates) or existing
    return create_job(
        prompt="Run Luminara morning briefing",
        schedule=schedule,
        name=name,
        script=script,
        no_agent=True,
        deliver=["local"],
    )


def ensure_luminara_outreach_tick_job(*, force: bool = False) -> dict:
    """Every 15 minutes — outreach tick (window + blacklist + due follow-ups)."""
    from cron.jobs import create_job, list_jobs, update_job

    script = str(
        (Path(__file__).resolve().parent.parent / "scripts" / "luminara_outreach_tick.py")
    )
    name = "Luminara outreach tick"
    existing = None
    for job in list_jobs(include_disabled=True):
        if (job.get("script") or "").replace("\\", "/").endswith(
            "scripts/luminara_outreach_tick.py"
        ):
            existing = job
            break
    schedule = os.environ.get("LUMINARA_OUTREACH_TICK_CRON", "*/15 * * * *")
    updates = {
        "schedule": schedule,
        "name": name,
        "script": script,
        "no_agent": True,
        "deliver": ["local"],
        "enabled": True,
    }
    if existing and not force:
        return existing
    if existing:
        return update_job(existing["id"], updates) or existing
    return create_job(
        prompt="Run Luminara outreach tick",
        schedule=schedule,
        name=name,
        script=script,
        no_agent=True,
        deliver=["local"],
    )


def sync_luminara_heartbeat_jobs() -> dict:
    """Sync ~/.luminara/HEARTBEAT.md into the Hermes cron store."""
    try:
        from agent.heartbeat import sync_heartbeat_cron_jobs

        stats = sync_heartbeat_cron_jobs()
        if stats.get("created") or stats.get("updated") or stats.get("removed"):
            logger.info(
                "HEARTBEAT.md sync: created=%s updated=%s removed=%s skipped=%s",
                stats.get("created", 0),
                stats.get("updated", 0),
                stats.get("removed", 0),
                stats.get("skipped", 0),
            )
        return stats
    except Exception as exc:
        logger.warning("HEARTBEAT.md sync failed: %s", exc)
        return {"error": str(exc)}


def ensure_luminara_ghost_revenue_weekly_job(*, force: bool = False) -> dict:
    """Monday 08:00 — Ghost MRR/churn summary to Telegram."""
    from cron.jobs import create_job, list_jobs, update_job

    script = str(
        (Path(__file__).resolve().parent.parent / "scripts" / "luminara_ghost_revenue_weekly.py")
    )
    name = "Luminara Ghost weekly revenue"
    schedule = os.environ.get("LUMINARA_GHOST_REVENUE_CRON", "0 8 * * 1")
    existing = None
    for job in list_jobs(include_disabled=True):
        if (job.get("script") or "").replace("\\", "/").endswith(
            "scripts/luminara_ghost_revenue_weekly.py"
        ):
            existing = job
            break
    updates = {
        "schedule": schedule,
        "name": name,
        "script": script,
        "no_agent": True,
        "deliver": ["local"],
        "enabled": True,
    }
    if existing and not force:
        return existing
    if existing:
        return update_job(existing["id"], updates) or existing
    return create_job(
        prompt="Ghost membership weekly MRR report to Telegram",
        schedule=schedule,
        name=name,
        script=script,
        no_agent=True,
        deliver=["local"],
    )


def register_default_luminara_jobs() -> None:
    """Idempotent registration of all Luminara-specific cron jobs."""
    try:
        job = ensure_luminara_weekly_intel_job()
        # Ensure stable id for upgrades
        if job.get("id") != JOB_ID:
            logger.info("Created luminara weekly intel job as %s", job.get("id"))
        ensure_luminara_sequence_followups_job()
        ensure_luminara_morning_briefing_job()
        ensure_luminara_outreach_tick_job()
        ensure_luminara_ghost_revenue_weekly_job()
        sync_luminara_heartbeat_jobs()
    except Exception as exc:
        logger.warning("Could not register Luminara cron jobs: %s", exc)
