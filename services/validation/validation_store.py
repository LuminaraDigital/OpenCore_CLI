"""Persist validation consensus and history."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from hermes_constants import get_hermes_home

from services.validation.models import ValidationConsensus

logger = logging.getLogger(__name__)


def _root() -> Path:
    p = get_hermes_home() / "validation"
    p.mkdir(parents=True, exist_ok=True)
    return p


def save_consensus(consensus: ValidationConsensus) -> None:
    path = _root() / "consensus"
    path.mkdir(parents=True, exist_ok=True)
    f = path / f"{consensus.task_id}.json"
    f.write_text(json.dumps(consensus.to_dict(), indent=2), encoding="utf-8")


def load_consensus(task_id: str) -> Optional[Dict[str, Any]]:
    f = _root() / "consensus" / f"{task_id}.json"
    if not f.is_file():
        return None
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def append_history(task_id: str, record: Dict[str, Any]) -> None:
    f = _root() / "history" / f"{task_id}.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")


def get_history(task_id: str) -> List[Dict[str, Any]]:
    f = _root() / "history" / f"{task_id}.jsonl"
    if not f.is_file():
        return []
    rows = []
    for line in f.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def stats() -> Dict[str, Any]:
    consensus_dir = _root() / "consensus"
    if not consensus_dir.is_dir():
        return {"total": 0, "approved": 0, "escalated": 0, "arbitration_rate": 0.0}
    approved = escalated = needs_review = rejected = 0
    total = 0
    for f in consensus_dir.glob("*.json"):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        total += 1
        fv = data.get("final_verdict")
        if fv == "approved":
            approved += 1
        elif fv == "escalate":
            escalated += 1
        elif fv == "needs_review":
            needs_review += 1
        elif fv == "rejected":
            rejected += 1
    return {
        "total": total,
        "approved": approved,
        "needs_review": needs_review,
        "rejected": rejected,
        "escalated": escalated,
        "arbitration_rate": round(escalated / total, 3) if total else 0.0,
        "avg_consensus_score": None,
    }
