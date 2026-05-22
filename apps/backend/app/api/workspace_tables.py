"""Workspace tables API — honest rows from SQLite + governance logs."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db

router = APIRouter(prefix="/workspace", tags=["workspace"])


@router.get("/tables")
async def list_workspace_tables():
    from services.luminara_tables.registry import list_tables

    return {"tables": list_tables()}


@router.get("/tables/{table_id}")
async def get_workspace_table(
    table_id: str,
    profile_id: str,
    limit: int = 500,
    db: Session = Depends(get_db),
):
    from services.luminara_tables.registry import query_table

    try:
        return query_table(table_id, db_session=db, profile_id=profile_id, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
