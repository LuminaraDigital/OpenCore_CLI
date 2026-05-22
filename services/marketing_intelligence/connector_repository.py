"""Load cached connector snapshots for intelligence runs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

from hermes_constants import get_hermes_home

from services.marketing_intelligence.fixtures import (
    MOCK_ADS_DATA,
    MOCK_EMAIL_DATA,
    MOCK_GA4_DATA,
    MOCK_GSC_DATA,
)

CONNECTOR_FILES = {
    "ga4": "ga4.json",
    "google_ads": "google_ads.json",
    "gsc": "gsc.json",
    "email": "email.json",
}


def _cache_dir(profile_id: str) -> Path:
    return get_hermes_home() / "connectors" / "cache" / profile_id


def _load_json(path: Path) -> Optional[Dict[str, Any]]:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def get_connector_snapshot(
    profile_id: str,
    *,
    demo_mode: Optional[bool] = None,
) -> Dict[str, Any]:
    """
    Return connector payloads keyed by ga4, google_ads, gsc, email.

    Uses cached files under ~/.luminara/connectors/cache/<profile_id>/ when
    present; falls back to fixtures when ``demo_mode`` is True.
    """
    if demo_mode is None:
        from services.luminara_honest import use_demo_fixtures

        demo_mode = use_demo_fixtures()

    cache = _cache_dir(profile_id)
    out: Dict[str, Any] = {}
    defaults = {
        "ga4": MOCK_GA4_DATA,
        "google_ads": MOCK_ADS_DATA,
        "gsc": MOCK_GSC_DATA,
        "email": MOCK_EMAIL_DATA,
    }

    for key, filename in CONNECTOR_FILES.items():
        cached = _load_json(cache / filename)
        if cached is not None:
            out[key] = cached
        elif demo_mode:
            out[key] = defaults[key]
        else:
            out[key] = None

    using_fixture: Dict[str, bool] = {}
    for key, filename in CONNECTOR_FILES.items():
        using_fixture[key] = _load_json(cache / filename) is None and demo_mode

    out["_meta"] = {
        "profile_id": profile_id,
        "cache_dir": str(cache),
        "using_fixture": using_fixture,
    }
    return out


def any_connector_connected(snapshot: Dict[str, Any]) -> bool:
    using = snapshot.get("_meta", {}).get("using_fixture", {})
    return not all(using.get(k, True) for k in CONNECTOR_FILES)
