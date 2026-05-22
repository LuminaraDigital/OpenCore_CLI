"""Setup / first-run routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas import (
    BootstrapRequest,
    CreateProfileRequest,
    OllamaHostRequest,
    PullModelRequest,
)
from app.services.business_dna_api import BusinessDnaApiService
from app.services.setup_service import SetupService
from app.state import get_app_state

router = APIRouter(prefix="/setup", tags=["setup"])


@router.post("/bootstrap")
async def bootstrap(body: BootstrapRequest):
    return SetupService().bootstrap(force=body.force)


@router.get("/ollama-config")
async def ollama_config():
    """Current Ollama endpoint from env + live probe."""
    from app.config import get_settings
    from app.env_loader import load_home_env
    from services.ollama_endpoint import get_configured_ollama_base, probe_ollama

    load_home_env(override=True)
    base = get_configured_ollama_base()
    probe = probe_ollama(base)
    return {
        "home": str(get_settings().home),
        "ollama_host": base,
        "probe": probe,
    }


@router.post("/ollama-host")
async def save_ollama_host(body: OllamaHostRequest):
    """Persist OLLAMA_HOST to ~/.luminara/.env and reload backend settings."""
    from app.config import reload_settings
    from app.env_loader import load_home_env, upsert_env_var
    from app.state import get_app_state
    from services.ollama_endpoint import normalize_ollama_base_url, probe_ollama

    normalized = normalize_ollama_base_url(body.host)
    upsert_env_var("OLLAMA_HOST", normalized)
    load_home_env(override=True)
    reload_settings()
    state = get_app_state()
    state.ollama.base_url = normalized
    await state.ollama.ping()
    probe = probe_ollama(normalized)
    return {
        "success": probe.get("reachable", False),
        "ollama_host": normalized,
        "probe": probe,
        "message": (
            f"Saved OLLAMA_HOST={normalized}"
            if probe.get("reachable")
            else (probe.get("hint") or probe.get("error") or "Host saved but not reachable")
        ),
    }


@router.post("/install-ollama")
async def install_ollama():
    state = get_app_state()
    ok = await state.ollama.ping()
    return {
        "installed": ok,
        "message": (
            "Ollama reachable at " + state.ollama.base_url
            if ok
            else "Install Ollama from https://ollama.com and ensure it is running."
        ),
        "detail": state.ollama.status_dict(),
    }


@router.get("/resolve-model")
async def resolve_model(model: str):
    """Preview which Ollama tag will be used (supports luminara-brain-* aliases)."""
    state = get_app_state()
    await state.ollama.ping()
    return state.ollama.resolve_model(model)


@router.post("/pull-model")
async def pull_model(body: PullModelRequest):
    state = get_app_state()
    result = await state.ollama.pull_model(body.model)
    if not result.get("success"):
        from fastapi import HTTPException

        raise HTTPException(status_code=502, detail=result.get("error", "Pull failed"))
    return result


@router.post("/create-profile")
async def create_profile(body: CreateProfileRequest, db: Session = Depends(get_db)):
    svc = BusinessDnaApiService(db)
    result = svc.save(body.data)
    return {"success": True, **result}


@router.get("/status")
async def setup_status():
    return SetupService().status()


@router.get("/google-oauth-status")
async def google_oauth_status():
    from app.env_loader import google_oauth_configured, load_home_env

    load_home_env(override=True)
    return {"configured": google_oauth_configured()}


@router.post("/reload-env")
async def reload_env():
    from app.env_loader import google_oauth_configured, load_home_env

    applied = load_home_env(override=True)
    return {"applied": applied, "google_oauth_configured": google_oauth_configured()}
