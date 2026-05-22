"""Persistent memory API for Luminara desktop."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(prefix="/memory", tags=["memory"])


class PreferenceBody(BaseModel):
    profile_id: str = "default"
    key: str
    value: Any = None


class LessonBody(BaseModel):
    profile_id: str = "default"
    summary: str
    category: str = "general"


@router.get("/context")
async def memory_context(profile_id: str = "default") -> Dict[str, Any]:
    from services.luminara_memory.store import (
        format_memory_context,
        get_preferences,
        list_campaign_results,
        list_lessons,
    )

    return {
        "profile_id": profile_id,
        "context_md": format_memory_context(profile_id),
        "preferences": get_preferences(profile_id),
        "lessons": list_lessons(profile_id, limit=20),
        "campaign_results": list_campaign_results(profile_id, limit=15),
    }


@router.post("/preferences")
async def set_memory_preference(body: PreferenceBody) -> Dict[str, Any]:
    from services.luminara_memory.store import set_preference

    return {"preferences": set_preference(body.profile_id, body.key, body.value)}


@router.post("/lessons")
async def add_lesson(body: LessonBody) -> Dict[str, Any]:
    from services.luminara_memory.store import append_lesson

    row = append_lesson(
        body.profile_id,
        summary=body.summary,
        category=body.category,
        source="api",
    )
    return {"lesson": row}
