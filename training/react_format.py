"""ReAct trajectory format helpers (Think / Act / Observe)."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

THINK_RE = re.compile(r"Think:\s*", re.I)
ACT_RE = re.compile(r"Act:\s*", re.I)
OBSERVE_RE = re.compile(r"Observe:\s*", re.I)


def assistant_turn(content: str) -> Dict[str, str]:
    return {"role": "assistant", "content": content}


def user_turn(content: str) -> Dict[str, str]:
    return {"role": "user", "content": content}


def tool_output_turn(output: str) -> Dict[str, str]:
    return user_turn(f"Tool Output: {output}")


def build_trajectory(
    trajectory_id: str,
    turns: List[Dict[str, str]],
    *,
    task_type: Optional[str] = None,
    reviewed: bool = False,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    row: Dict[str, Any] = {"id": trajectory_id, "conversations": turns}
    meta = dict(metadata or {})
    if task_type:
        meta["task_type"] = task_type
    meta["reviewed"] = reviewed
    if meta:
        row["metadata"] = meta
    return row


def has_react_format(text: str) -> bool:
    return bool(THINK_RE.search(text) and ACT_RE.search(text))


def extract_fit_score(text: str) -> Optional[float]:
    m = re.search(r"fit_score\s*[=:]\s*(\d+(?:\.\d+)?)", text, re.I)
    if m:
        return float(m.group(1))
    m = re.search(r"Fit score:\s*(\d+(?:\.\d+)?)\s*/\s*10", text, re.I)
    if m:
        return float(m.group(1))
    m = re.search(r"(\d+(?:\.\d+)?)\s*/\s*10", text)
    if m:
        return float(m.group(1))
    return None
