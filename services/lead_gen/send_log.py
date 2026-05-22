"""Structured outbound email log (Google Sheets–style audit trail)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from hermes_constants import get_hermes_home

LOG_FILENAME = "email_outreach_log.jsonl"
MAX_LINES = 5000


def _log_path() -> Path:
    return get_hermes_home() / "governance" / LOG_FILENAME


def append_send_record(
    *,
    to: str,
    subject: str,
    channel: str,
    lead_id: Optional[str] = None,
    profile_id: Optional[str] = None,
    approval_id: Optional[str] = None,
    sequence_step: Optional[int] = None,
    branded: bool = True,
    success: bool = True,
    error: Optional[str] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    row = {
        "at": datetime.now(timezone.utc).isoformat(),
        "to": to,
        "subject": subject[:200],
        "channel": channel,
        "lead_id": lead_id,
        "profile_id": profile_id,
        "approval_id": approval_id,
        "sequence_step": sequence_step,
        "branded": branded,
        "success": success,
        "error": error,
    }
    if extra:
        row.update(extra)
    path = _log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    _trim_log(path)
    return row


def list_send_records(
    *,
    profile_id: Optional[str] = None,
    lead_id: Optional[str] = None,
    limit: int = 100,
) -> List[Dict[str, Any]]:
    path = _log_path()
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    rows: List[Dict[str, Any]] = []
    for line in reversed(lines):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if profile_id and row.get("profile_id") != profile_id:
            continue
        if lead_id and row.get("lead_id") != lead_id:
            continue
        rows.append(row)
        if len(rows) >= limit:
            break
    return rows


def _trim_log(path: Path) -> None:
    if not path.is_file():
        return
    lines = path.read_text(encoding="utf-8").splitlines()
    if len(lines) <= MAX_LINES:
        return
    keep = lines[-MAX_LINES:]
    path.write_text("\n".join(keep) + "\n", encoding="utf-8")
