"""SQLite + file cache for connector sync payloads."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from hermes_constants import get_hermes_home

logger = logging.getLogger(__name__)

CONNECTOR_KEYS = ("ga4", "google_ads", "gsc", "email")

_FILE_NAMES = {
    "ga4": "ga4.json",
    "google_ads": "google_ads.json",
    "gsc": "gsc.json",
    "search_console": "gsc.json",
    "email": "email.json",
}


def _normalize_key(connector_type: str) -> str:
    if connector_type == "search_console":
        return "gsc"
    return connector_type


def _cache_dir(profile_id: str) -> Path:
    return get_hermes_home() / "connectors" / "cache" / profile_id


def _file_path(profile_id: str, connector_type: str) -> Path:
    key = _normalize_key(connector_type)
    name = _FILE_NAMES.get(key, f"{key}.json")
    return _cache_dir(profile_id) / name


def save_cache(
    profile_id: str,
    connector_type: str,
    data: Dict[str, Any],
    *,
    db_session=None,
) -> None:
    """Persist to JSON file and optional SQLAlchemy ``connector_cache`` row."""
    key = _normalize_key(connector_type)
    payload = {**data, "_synced_at": datetime.now(timezone.utc).isoformat()}
    path = _file_path(profile_id, key)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    if db_session is not None:
        try:
            from services.connectors.db_cache import upsert_connector_cache_row

            upsert_connector_cache_row(db_session, profile_id, key, payload)
        except Exception as exc:
            logger.warning("SQL connector_cache write failed: %s", exc)


def load_cache(
    profile_id: str,
    connector_type: str,
    *,
    db_session=None,
) -> Optional[Dict[str, Any]]:
    key = _normalize_key(connector_type)
    if db_session is not None:
        try:
            from services.connectors.db_cache import load_connector_cache_column

            row = load_connector_cache_column(db_session, profile_id, key)
            if row:
                return row
        except Exception as exc:
            logger.debug("SQL cache read failed: %s", exc)

    path = _file_path(profile_id, key)
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def last_sync_time(
    profile_id: str,
    connector_type: str,
    *,
    db_session=None,
) -> Optional[datetime]:
    data = load_cache(profile_id, connector_type, db_session=db_session)
    if not data:
        return None
    raw = data.get("_synced_at")
    if not raw:
        return None
    try:
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except ValueError:
        return None
