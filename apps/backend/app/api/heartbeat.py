"""HEARTBEAT.md declarative scheduler — status and manual sync."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/heartbeat", tags=["heartbeat"])


@router.get("/status")
async def heartbeat_status():
    from agent.heartbeat import heartbeat_path, load_heartbeat_tasks

    path = heartbeat_path()
    tasks = load_heartbeat_tasks(path)
    enabled = [t for t in tasks if t.enabled]
    return {
        "path": str(path),
        "exists": path.is_file(),
        "task_count": len(tasks),
        "enabled_count": len(enabled),
        "enabled_slugs": [t.slug for t in enabled],
        "example_fragment": "skills/opencore-defaults/HEARTBEAT.ghost-content.md",
        "docs": "docs/HEARTBEAT_GHOST_CONTENT.md",
    }


@router.post("/sync")
async def heartbeat_sync():
    from hermes_cli.luminara_cron import sync_luminara_heartbeat_jobs

    return sync_luminara_heartbeat_jobs()
