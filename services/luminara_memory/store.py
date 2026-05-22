"""Profile-scoped memory under ~/.luminara/memory/<profile_id>/."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from hermes_constants import get_hermes_home


def get_luminara_home() -> Path:
    return get_hermes_home()

MAX_LESSONS = 200
MAX_CAMPAIGN_ROWS = 100
MAX_SESSION_NOTES = 50


def _profile_dir(profile_id: str) -> Path:
    root = get_luminara_home() / "memory" / (profile_id or "default")
    root.mkdir(parents=True, exist_ok=True)
    return root


def _append_jsonl(path: Path, row: Dict[str, Any], *, max_lines: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
        if len(lines) > max_lines:
            path.write_text("\n".join(lines[-max_lines:]) + "\n", encoding="utf-8")
    except OSError:
        pass


def _read_jsonl(path: Path, *, limit: int = 20) -> List[Dict[str, Any]]:
    if not path.is_file():
        return []
    rows: List[Dict[str, Any]] = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    except OSError:
        return []
    return rows[-limit:]


def get_preferences(profile_id: str) -> Dict[str, Any]:
    path = _profile_dir(profile_id) / "preferences.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def set_preference(profile_id: str, key: str, value: Any) -> Dict[str, Any]:
    prefs = get_preferences(profile_id)
    prefs[key] = value
    prefs["_updated_at"] = datetime.now(timezone.utc).isoformat()
    path = _profile_dir(profile_id) / "preferences.json"
    path.write_text(json.dumps(prefs, indent=2), encoding="utf-8")
    return prefs


def append_lesson(
    profile_id: str,
    *,
    summary: str,
    category: str = "campaign",
    source: str = "reflection",
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    row = {
        "at": datetime.now(timezone.utc).isoformat(),
        "summary": summary[:2000],
        "category": category,
        "source": source,
        "metadata": metadata or {},
    }
    _append_jsonl(
        _profile_dir(profile_id) / "lessons.jsonl",
        row,
        max_lines=MAX_LESSONS,
    )
    return row


def append_campaign_result(
    profile_id: str,
    *,
    campaign_id: str,
    stats: Dict[str, Any],
    note: str = "",
) -> Dict[str, Any]:
    row = {
        "at": datetime.now(timezone.utc).isoformat(),
        "campaign_id": campaign_id,
        "stats": stats,
        "note": note[:500],
    }
    _append_jsonl(
        _profile_dir(profile_id) / "campaign_results.jsonl",
        row,
        max_lines=MAX_CAMPAIGN_ROWS,
    )
    return row


def append_session_note(
    profile_id: str,
    *,
    summary: str,
    session_id: Optional[str] = None,
) -> Dict[str, Any]:
    row = {
        "at": datetime.now(timezone.utc).isoformat(),
        "session_id": session_id,
        "summary": summary[:1500],
    }
    _append_jsonl(
        _profile_dir(profile_id) / "session_notes.jsonl",
        row,
        max_lines=MAX_SESSION_NOTES,
    )
    return row


def list_lessons(profile_id: str, *, limit: int = 20) -> List[Dict[str, Any]]:
    return _read_jsonl(_profile_dir(profile_id) / "lessons.jsonl", limit=limit)


def list_campaign_results(profile_id: str, *, limit: int = 15) -> List[Dict[str, Any]]:
    return _read_jsonl(_profile_dir(profile_id) / "campaign_results.jsonl", limit=limit)


def format_memory_context(profile_id: str, *, max_chars: int = 3500) -> str:
    """Compact block for copilot / briefing system prompts."""
    prefs = get_preferences(profile_id)
    lessons = list_lessons(profile_id, limit=8)
    campaigns = list_campaign_results(profile_id, limit=5)
    if not prefs and not lessons and not campaigns:
        return ""

    lines = ["## Luminara memory (persistent — use when advising)"]
    if prefs:
        skip = {"_updated_at"}
        pref_lines = [
            f"- {k}: {v}"
            for k, v in prefs.items()
            if k not in skip and v is not None and str(v).strip()
        ]
        if pref_lines:
            lines.append("**Preferences**")
            lines.extend(pref_lines[:12])

    if lessons:
        lines.append("**Lessons learned**")
        for row in lessons[-6:]:
            lines.append(f"- {row.get('summary', '')[:280]}")

    if campaigns:
        lines.append("**Recent campaign results**")
        for row in campaigns[-4:]:
            cid = row.get("campaign_id", "—")
            stats = row.get("stats") or {}
            lines.append(
                f"- `{cid}`: {stats.get('leads', stats.get('lead_count', '—'))} leads "
                f"(warm {stats.get('warm', stats.get('total_warm', 0))})"
            )

    text = "\n".join(lines)
    return text[:max_chars]
