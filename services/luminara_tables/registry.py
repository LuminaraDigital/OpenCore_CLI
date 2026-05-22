"""Export leads, approvals, sends, campaigns as spreadsheet-like tables (real rows only)."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from services.lead_gen.lead_metadata import is_suppressed, parse_lead_meta
from services.lead_gen.send_log import list_send_records


TABLE_SCHEMAS: Dict[str, Dict[str, Any]] = {
    "leads": {
        "name": "Leads",
        "description": "ICP pipeline — one row per business.",
        "columns": [
            "id",
            "business_name",
            "industry",
            "location",
            "fit_score",
            "status",
            "campaign_id",
            "warm_branch",
            "suppressed",
        ],
    },
    "approvals": {
        "name": "Approvals",
        "description": "Pending and resolved actions requiring human sign-off.",
        "columns": ["id", "type", "title", "status", "risk_level", "created_at"],
    },
    "outreach_sends": {
        "name": "Outreach sends",
        "description": "Audit log of emails sent (from governance log).",
        "columns": ["at", "to", "subject", "channel", "lead_id", "success"],
    },
    "campaigns": {
        "name": "Campaign roll-up",
        "description": "Aggregated counts per campaign_id (from lead metadata).",
        "columns": ["campaign_id", "leads", "warm", "suppressed"],
    },
}


def list_tables() -> List[Dict[str, Any]]:
    return [
        {"id": tid, **meta}
        for tid, meta in TABLE_SCHEMAS.items()
    ]


def query_table(
    table_id: str,
    *,
    db_session,
    profile_id: str,
    limit: int = 500,
) -> Dict[str, Any]:
    if table_id not in TABLE_SCHEMAS:
        raise ValueError(f"Unknown table: {table_id}")

    meta = TABLE_SCHEMAS[table_id]
    if table_id == "leads":
        rows = _table_leads(db_session, profile_id, limit)
    elif table_id == "approvals":
        rows = _table_approvals(db_session, profile_id, limit)
    elif table_id == "outreach_sends":
        rows = _table_sends(profile_id, limit)
    elif table_id == "campaigns":
        rows = _table_campaigns(db_session, profile_id)
    else:
        rows = []

    return {
        "table_id": table_id,
        "name": meta["name"],
        "columns": meta["columns"],
        "rows": rows,
        "row_count": len(rows),
        "source": "live",
    }


def _table_leads(db_session, profile_id: str, limit: int) -> List[Dict[str, Any]]:
    from app.db import repositories as repo

    leads = repo.list_leads(db_session, profile_id=profile_id)[:limit]
    out: List[Dict[str, Any]] = []
    for lead in leads:
        notes = parse_lead_meta(lead.research_notes)
        eng = notes.get("engagement") or {}
        out.append(
            {
                "id": lead.id,
                "business_name": lead.business_name,
                "industry": notes.get("industry") or "",
                "location": notes.get("location") or "",
                "fit_score": lead.fit_score,
                "status": lead.status,
                "campaign_id": notes.get("campaign_id") or "",
                "warm_branch": bool(eng.get("warm_branch")),
                "suppressed": is_suppressed(notes),
            }
        )
    return out


def _table_approvals(db_session, profile_id: str, limit: int) -> List[Dict[str, Any]]:
    from app.db import repositories as repo

    pending = repo.list_pending_approvals(db_session)
    history = repo.list_approval_history(db_session, limit=limit)
    rows = list({r.id: r for r in pending + history}.values())
    if profile_id:
        rows = [r for r in rows if r.profile_id in (None, profile_id)]
    rows.sort(key=lambda r: r.created_at or "", reverse=True)
    rows = rows[:limit]
    return [
        {
            "id": r.id,
            "type": r.type,
            "title": r.title,
            "status": r.status,
            "risk_level": r.risk_level,
            "created_at": r.created_at.isoformat() if r.created_at else "",
        }
        for r in rows
    ]


def _table_sends(profile_id: str, limit: int) -> List[Dict[str, Any]]:
    return list_send_records(profile_id=profile_id, limit=limit)


def _table_campaigns(db_session, profile_id: str) -> List[Dict[str, Any]]:
    from services.lead_gen.sequence_scheduler import campaign_performance_summary

    from app.db import repositories as repo

    leads = repo.list_leads(db_session, profile_id=profile_id)
    metas = [parse_lead_meta(l.research_notes) for l in leads]
    summary = campaign_performance_summary(metas)
    rows: List[Dict[str, Any]] = []
    for cid, bucket in (summary.get("by_campaign") or {}).items():
        rows.append(
            {
                "campaign_id": cid,
                "leads": bucket.get("leads", 0),
                "warm": bucket.get("warm", 0),
                "suppressed": bucket.get("suppressed", 0),
            }
        )
    return rows
