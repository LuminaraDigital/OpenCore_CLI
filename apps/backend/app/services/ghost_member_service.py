"""Ghost webhook → Luminara leads CRM (backend DB session)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.db import repositories as repo
from services.lead_gen.lead_metadata import dump_lead_meta, parse_lead_meta


def _find_lead_by_email(db: Session, profile_id: str, email: str):
    email = email.lower()
    for lead in repo.list_leads(db, profile_id=profile_id):
        meta = parse_lead_meta(lead.research_notes)
        if (meta.get("email") or "").lower() == email:
            return lead
        ghost = meta.get("ghost") or {}
        if str(ghost.get("email") or "").lower() == email:
            return lead
    return None


def _resolve_profile_id(db: Session, profile_id: str) -> str:
    """Use a business_profiles row that exists (leads FK)."""
    if profile_id and repo.get_business_profile(db, profile_id):
        return profile_id
    rows = repo.list_business_profiles(db)
    if rows:
        return rows[0].id
    return profile_id


def upsert_audience_lead(
    db: Session,
    *,
    profile_id: str,
    member: Dict[str, Any],
    event: str,
    post_slug: str = "",
) -> Dict[str, Any]:
    email = (member.get("email") or "").strip().lower()
    if not email:
        return {"skipped": True, "reason": "no_email"}

    profile_id = _resolve_profile_id(db, profile_id)
    if not repo.get_business_profile(db, profile_id):
        return {
            "skipped": True,
            "reason": "no_business_profile",
            "hint": "Create a Business DNA profile in Luminara before Ghost lead capture.",
        }

    meta = {
        "email": email,
        "source": "ghost_newsletter",
        "ghost": {
            "member_id": member.get("id"),
            "email": email,
            "tier": member.get("tier"),
            "tier_label": member.get("tier_label"),
            "last_event": event,
            "post_slug": post_slug,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        },
        "audience": True,
    }

    existing = _find_lead_by_email(db, profile_id, email)
    fit = 7.0 if member.get("tier") == "paid" else 5.5

    if existing:
        merged = parse_lead_meta(existing.research_notes)
        merged.update(meta)
        ghost = dict(merged.get("ghost") or {})
        ghost.update(meta["ghost"])
        merged["ghost"] = ghost
        repo.update_lead(
            db,
            existing.id,
            research_notes=dump_lead_meta(merged),
            fit_score=max(float(existing.fit_score or 0), fit),
        )
        return {"lead_id": existing.id, "created": False}

    row = repo.create_lead(
        db,
        profile_id=profile_id,
        business_name=member.get("name") or email,
        website="",
        fit_score=fit,
        research_notes=dump_lead_meta(meta),
    )
    repo.update_lead(db, row.id, status="researched")
    return {"lead_id": row.id, "created": True}
