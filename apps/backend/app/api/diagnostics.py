"""Diagnostics and repair routes."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.session import get_db, init_db
from app.schemas import ResetProfileRequest
from app.services.business_dna_api import BusinessDnaApiService
from app.state import get_app_state

router = APIRouter(prefix="/diagnostics", tags=["diagnostics"])


@router.get("/health-check")
async def health_check():
    state = get_app_state()
    settings = get_settings()
    ghost_block = {}
    try:
        from app.services.ghost_service import GhostService

        ghost_block = GhostService().health_enrichment()
    except Exception:
        ghost_block = {"ghost_available": False}
    return {
        "status": "ok",
        "version": "1.0.0",
        "home": str(settings.home),
        "ollama": state.ollama.status_dict(),
        "qdrant": state.qdrant.status_dict(),
        "hermes": state.hermes.status_dict(),
        "obliteratus": state.obliteratus.status_dict() if state.obliteratus else {},
        "scheduler": state.scheduler_running,
        "ghost": ghost_block,
    }


@router.get("/ollama-probe")
async def ollama_probe(host: str | None = None):
    """Probe Ollama (or OLOL proxy) — validates URL shape and connectivity."""
    from services.ollama_endpoint import probe_ollama

    return probe_ollama(host)


@router.get("/copilot-agent")
async def copilot_agent_status():
    """Whether desktop chat can run Hermes with Tavily/Firecrawl/web tools."""
    from app.services import copilot_hermes_bridge as bridge

    bridge._bootstrap_hermes_home()
    try:
        from agent.web_search_registry import list_providers

        providers = [p.name for p in list_providers()]
    except Exception as exc:
        providers = []
        prov_err = str(exc)
    else:
        prov_err = None

    runtime = {}
    try:
        runtime = bridge._resolve_agent_runtime()
    except Exception as exc:
        runtime = {"error": str(exc)}

    return {
        "agent_enabled": bridge.copilot_agent_enabled(),
        "web_tools_configured": bridge.web_tools_configured(),
        "web_providers": providers,
        "web_providers_error": prov_err,
        "runtime_provider": runtime.get("provider"),
        "runtime_model": runtime.get("model"),
        "runtime_base_url": runtime.get("base_url"),
        "runtime_error": runtime.get("error"),
        "tavily_key_set": bool(__import__("os").environ.get("TAVILY_API_KEY")),
        "firecrawl_key_set": bool(__import__("os").environ.get("FIRECRAWL_API_KEY")),
        "openrouter_key_set": bool(__import__("os").environ.get("OPENROUTER_API_KEY")),
    }


@router.post("/repair-runtime")
async def repair_runtime():
    state = get_app_state()
    await state.ollama.ping()
    await state.qdrant.ping()
    state.hermes.load_profile()
    return {
        "ollama": state.ollama.reachable,
        "qdrant": state.qdrant.reachable,
        "hermes": state.hermes.loaded,
    }


@router.get("/export-logs")
async def export_logs():
    settings = get_settings()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in settings.logs_dir.glob("*.log"):
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
                redacted = _redact_secrets(text)
                zf.writestr(path.name, redacted)
            except OSError:
                continue
        if not zf.namelist():
            zf.writestr("README.txt", "No log files found.")
    buf.seek(0)
    return Response(
        content=buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=luminara-logs.zip"},
    )


@router.post("/reset-profile")
async def reset_profile(body: ResetProfileRequest, db: Session = Depends(get_db)):
    if not body.confirm:
        raise HTTPException(
            status_code=400,
            detail="Set confirm=true to reset profile data",
        )
    home = get_settings().home
    path = home / "business_dna" / f"{body.profile_id}.json"
    if path.is_file():
        path.unlink()
    from app.db import repositories as repo
    from app.db.models import Lead, ActionQueueItem, ConnectorStatusRow, Report

    for model, col in (
        (Lead, Lead.profile_id),
        (ActionQueueItem, ActionQueueItem.profile_id),
        (ConnectorStatusRow, ConnectorStatusRow.profile_id),
        (Report, Report.profile_id),
    ):
        db.query(model).filter(col == body.profile_id).delete()
    db.commit()
    init_db()
    return {"success": True, "profile_id": body.profile_id}


def _redact_secrets(text: str) -> str:
    import re

    patterns = [
        (r"(api[_-]?key[\"']?\s*[:=]\s*)[^\s\"']+", r"\1[REDACTED]"),
        (r"(Bearer\s+)[A-Za-z0-9._-]+", r"\1[REDACTED]"),
        (r"(sk-[A-Za-z0-9]{8,})", "[REDACTED]"),
    ]
    out = text
    for pattern, repl in patterns:
        out = re.sub(pattern, repl, out, flags=re.IGNORECASE)
    return out
