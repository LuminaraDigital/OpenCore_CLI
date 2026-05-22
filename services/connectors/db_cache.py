"""SQLAlchemy helpers for connector_cache table (optional backend DB)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional


def upsert_connector_cache_row(session, profile_id: str, connector_key: str, data: Dict[str, Any]) -> None:
    from app.db.models import ConnectorCache

    row = session.get(ConnectorCache, profile_id)
    blob = json.dumps(data, ensure_ascii=False)
    now = datetime.now(timezone.utc)
    if row is None:
        row = ConnectorCache(profile_id=profile_id, updated_at=now)
        session.add(row)
    if connector_key == "ga4":
        row.ga4 = blob
    elif connector_key == "google_ads":
        row.google_ads = blob
    elif connector_key == "gsc":
        row.search_console = blob
    elif connector_key == "email":
        row.email = blob
    row.updated_at = now
    session.flush()


def load_connector_cache_column(session, profile_id: str, connector_key: str) -> Optional[Dict[str, Any]]:
    from app.db.models import ConnectorCache

    row = session.get(ConnectorCache, profile_id)
    if not row:
        return None
    raw = None
    if connector_key == "ga4":
        raw = row.ga4
    elif connector_key == "google_ads":
        raw = row.google_ads
    elif connector_key == "gsc":
        raw = row.search_console
    elif connector_key == "email":
        raw = row.email
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None
