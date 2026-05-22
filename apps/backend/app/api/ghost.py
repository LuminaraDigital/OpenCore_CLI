"""Ghost.build Postgres — optional database superpowers (additive)."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.ghost_service import GhostService
from services.ghost_build.cli import GhostCliError

router = APIRouter(prefix="/ghost", tags=["ghost"])


class GhostForkRequest(BaseModel):
    source: Optional[str] = None
    name: Optional[str] = None


class GhostCreateMainRequest(BaseModel):
    name: Optional[str] = Field(default=None, description="Default: luminara-main")


class GhostDeleteRequest(BaseModel):
    name: str
    confirm: bool = True


class GhostConnectRequest(BaseModel):
    read_only: bool = False


@router.get("/status")
async def ghost_status():
    return GhostService().status()


@router.get("/databases")
async def ghost_list():
    try:
        return GhostService().list_databases()
    except GhostCliError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/create-main")
async def ghost_create_main(body: GhostCreateMainRequest):
    try:
        return GhostService().ensure_main(body.name)
    except GhostCliError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/fork")
async def ghost_fork(body: GhostForkRequest):
    try:
        return GhostService().fork_snapshot(source=body.source, name=body.name)
    except GhostCliError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/connect/{name}")
async def ghost_connect(name: str, read_only: bool = False):
    try:
        return GhostService().connect(name, read_only=read_only)
    except GhostCliError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/connect/{name}/snippet")
async def ghost_connect_snippet(name: str):
    try:
        return GhostService().apply_env_preview(name)
    except GhostCliError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/delete")
async def ghost_delete(body: GhostDeleteRequest):
    if not body.confirm:
        raise HTTPException(status_code=400, detail="Set confirm=true")
    try:
        return GhostService().delete_database(body.name)
    except GhostCliError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/mcp-snippet")
async def ghost_mcp_snippet():
    return GhostService().mcp_config_snippet()
