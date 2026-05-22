"""Process-global swarm activity state for API + dashboard."""

from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from services.swarms.models import AgentActivity, SwarmActivityState

_lock = threading.Lock()
_state = SwarmActivityState()
_sessions: List[Dict[str, Any]] = []


def get_activity() -> SwarmActivityState:
    with _lock:
        return SwarmActivityState(
            active=_state.active,
            workflow_type=_state.workflow_type,
            step=_state.step,
            completed=_state.completed,
            total=_state.total,
            agents=list(_state.agents),
            learnings_count=_state.learnings_count,
            eta_seconds=_state.eta_seconds,
        )


def start_session(
    workflow_type: str,
    agents: List[str],
    total_steps: int,
) -> str:
    session_id = str(uuid.uuid4())
    with _lock:
        _state.active = True
        _state.workflow_type = workflow_type  # type: ignore
        _state.step = "Initialising swarm"
        _state.completed = 0
        _state.total = total_steps
        _state.agents = [
            AgentActivity(id=a.replace(" ", "-"), name=a, status="idle")
            for a in agents
        ]
        _state.learnings_count = 0
        _state.eta_seconds = max(30, total_steps * 15)
        _sessions.insert(
            0,
            {
                "session_id": session_id,
                "workflow_type": workflow_type,
                "started_at": datetime.now(timezone.utc).isoformat(),
                "agents": agents,
            },
        )
        _sessions[:] = _sessions[:50]
    return session_id


def update_step(step: str, completed: Optional[int] = None) -> None:
    with _lock:
        _state.step = step
        if completed is not None:
            _state.completed = completed


def set_agent_status(agent_id: str, status: str) -> None:
    with _lock:
        for a in _state.agents:
            if a.id == agent_id or a.name == agent_id:
                a.status = status  # type: ignore


def add_learnings(count: int = 1) -> None:
    with _lock:
        _state.learnings_count += count


def end_session() -> None:
    with _lock:
        _state.active = False
        _state.step = "Complete"
        for a in _state.agents:
            a.status = "done"


def list_sessions(limit: int = 20) -> List[Dict[str, Any]]:
    with _lock:
        return list(_sessions[:limit])
