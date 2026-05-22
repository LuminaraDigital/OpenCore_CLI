"""
Luminara Desktop backend — local control plane API.

Run: uvicorn app.main:app --host 127.0.0.1 --port 8742
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import API_HOST, API_PORT, APP_VERSION, CORS_ALLOW_ORIGINS, CORS_ORIGIN_REGEX
from app.env_loader import load_home_env

load_home_env(override=True)
from app.db.session import init_db
from app.jobs.scheduler import register_jobs, shutdown_scheduler
from app.schemas import FullHealthResponse, HealthResponse
from app.state import AppState, get_app_state, set_app_state

from app.api import (
    approvals,
    auth,
    business_dna,
    client_portal,
    connectors,
    exchange,
    bridge,
    workspace_tables,
    outreach_tracking,
    copilotkit,
    diagnostics,
    ghost,
    ghost_cms,
    ghost_monetisation,
    heartbeat,
    execution,
    swarms,
    training,
    kanban,
    validation,
    qa,
    provenance,
    intelligence,
    luminara_memory,
    leads,
    reports,
    setup,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("luminara.backend")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Luminara Desktop backend")
    init_db()

    state = AppState()
    set_app_state(state)

    await state.ollama.ping()
    await state.qdrant.ping()
    state.hermes.load_profile()

    try:
        from app.services.copilot_hermes_bridge import _bootstrap_hermes_home

        _bootstrap_hermes_home()
        logger.info("Copilot web plugins loaded for agent chat")
    except Exception as exc:
        logger.warning("Copilot plugin bootstrap failed: %s", exc)

    sched = register_jobs()
    state.scheduler_running = sched.running

    try:
        from hermes_cli.luminara_cron import register_default_luminara_jobs

        register_default_luminara_jobs()
    except Exception as exc:
        logger.debug("Hermes cron registration skipped: %s", exc)

    try:
        from services.kanban.kanban_db import ensure_luminara_board
        from services.kanban.dispatcher_manager import get_dispatcher

        ensure_luminara_board()
        get_dispatcher().start()
        from services.kanban.heartbeat_monitor import start_heartbeat_monitor

        start_heartbeat_monitor()
        logger.info("Kanban dispatcher + heartbeat monitor auto-started")
    except Exception as exc:
        logger.debug("Kanban dispatcher auto-start skipped: %s", exc)

    yield

    try:
        from services.kanban.dispatcher_manager import get_dispatcher
        from services.kanban.heartbeat_monitor import stop_heartbeat_monitor

        stop_heartbeat_monitor()
        get_dispatcher().stop()
    except Exception:
        pass

    logger.info("Shutting down Luminara Desktop backend")
    shutdown_scheduler()
    state.scheduler_running = False


app = FastAPI(
    title="Luminara Desktop API",
    version=APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(CORS_ALLOW_ORIGINS),
    allow_origin_regex=CORS_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(setup.router)
app.include_router(business_dna.router)
app.include_router(intelligence.router)
app.include_router(luminara_memory.router)
app.include_router(approvals.router)
app.include_router(leads.router)
app.include_router(outreach_tracking.router)
app.include_router(connectors.router)
app.include_router(reports.router)
app.include_router(diagnostics.router)
app.include_router(ghost.router)
app.include_router(ghost_cms.router)
app.include_router(ghost_monetisation.router)
try:
    from app.db.session import session_scope
    from app.services.ghost_member_service import upsert_audience_lead
    from tools.ghost_webhook_handler import router as ghost_webhook_router
    from tools.ghost_webhook_handler import set_lead_upsert_hook

    def _ghost_lead_hook(**kwargs):
        with session_scope() as db:
            return upsert_audience_lead(db, **kwargs)

    set_lead_upsert_hook(_ghost_lead_hook)
    app.include_router(ghost_webhook_router)
    logger.info("Ghost member webhooks mounted at /opencore/webhooks/ghost/*")
except Exception as exc:
    logger.warning("Ghost webhooks not mounted: %s", exc)
app.include_router(heartbeat.router)
app.include_router(copilotkit.router)
app.include_router(execution.router)
app.include_router(swarms.router)
app.include_router(training.router)
app.include_router(kanban.router)
app.include_router(validation.router)
app.include_router(qa.router)
app.include_router(provenance.router)
app.include_router(auth.router)
app.include_router(client_portal.router)
app.include_router(exchange.router)
app.include_router(bridge.router)
app.include_router(workspace_tables.router)


@app.get("/health", response_model=HealthResponse)
async def health():
    state = get_app_state()
    return HealthResponse(
        status="ok",
        version=APP_VERSION,
        ollama=state.ollama.reachable,
        qdrant=state.qdrant.reachable,
        hermes=state.hermes.loaded,
    )


@app.get("/health/full", response_model=FullHealthResponse)
async def health_full():
    state = get_app_state()
    return FullHealthResponse(
        status="ok",
        version=APP_VERSION,
        ollama=state.ollama.status_dict(),
        qdrant=state.qdrant.status_dict(),
        hermes=state.hermes.status_dict(),
        obliteratus=state.obliteratus.status_dict() if state.obliteratus else {},
        scheduler_running=state.scheduler_running,
        database="ok",
    )


def run():
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=API_HOST,
        port=API_PORT,
        reload=False,
    )


if __name__ == "__main__":
    run()
