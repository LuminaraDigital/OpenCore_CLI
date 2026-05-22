"""Immutable append-only audit trail."""

from __future__ import annotations

import csv
import json
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
from typing import List, Optional

from hermes_constants import get_hermes_home


@dataclass(frozen=True)
class AuditEntry:
    id: str
    action_type: str
    actor: str
    payload_summary: str
    outcome: str
    created_at: str
    profile_id: Optional[str] = None
    approval_id: Optional[str] = None


def _log_path(profile_id: Optional[str] = None) -> Path:
    base = get_hermes_home() / "governance" / "audit"
    if profile_id:
        return base / f"{profile_id}.jsonl"
    return base / "global.jsonl"


def log_action(
    action_type: str,
    actor: str,
    payload_summary: str,
    outcome: str = "ok",
    *,
    approval_id: Optional[str] = None,
    profile_id: Optional[str] = None,
) -> AuditEntry:
    """Append an immutable audit entry (file-backed)."""
    entry = AuditEntry(
        id=str(uuid.uuid4()),
        action_type=action_type,
        actor=actor,
        payload_summary=payload_summary,
        outcome=outcome,
        created_at=datetime.now(timezone.utc).isoformat(),
        profile_id=profile_id,
        approval_id=approval_id,
    )
    path = _log_path(profile_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(entry.__dict__, ensure_ascii=False)
    with path.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    global_path = _log_path(None)
    if path != global_path:
        with global_path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    return entry


def get_log(profile_id: Optional[str] = None, limit: int = 100) -> List[AuditEntry]:
    path = _log_path(profile_id)
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    entries: List[AuditEntry] = []
    for line in lines[-limit:]:
        try:
            data = json.loads(line)
            entries.append(AuditEntry(**data))
        except (json.JSONDecodeError, TypeError):
            continue
    return list(reversed(entries))


def export_log(profile_id: Optional[str] = None) -> str:
    entries = get_log(profile_id, limit=10_000)
    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["id", "created_at", "action_type", "actor", "outcome", "approval_id", "payload_summary"]
    )
    for e in entries:
        writer.writerow(
            [e.id, e.created_at, e.action_type, e.actor, e.outcome, e.approval_id or "", e.payload_summary]
        )
    return buf.getvalue()
