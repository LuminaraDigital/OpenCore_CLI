"""Multi-agent memory directory layout (Phase 4 prep).

Creates profile-scoped memory folders for the main agent and specialist
agents without changing the built-in ``MemoryStore`` paths used today.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import List, Tuple

from hermes_constants import get_hermes_home

logger = logging.getLogger(__name__)

# (agent_id, relative path under HERMES_HOME)
AGENT_MEMORY_SCOPES: List[Tuple[str, Path]] = [
    ("main", Path("memories")),
    ("seo-agent", Path("agents") / "seo-agent" / "memories"),
    ("shopify-agent", Path("agents") / "shopify-agent" / "memories"),
    ("web3-engineer", Path("agents") / "web3-engineer" / "memories"),
    ("marketing-manager", Path("agents") / "marketing-manager" / "memories"),
]


def ensure_multi_agent_memory_dirs(home: Path | None = None) -> List[Path]:
    """Create memory directories for main + specialist agents (idempotent)."""
    root = home or get_hermes_home()
    created: List[Path] = []
    for agent_id, rel in AGENT_MEMORY_SCOPES:
        path = (root / rel).resolve()
        path.mkdir(parents=True, exist_ok=True)
        keep = path / ".gitkeep"
        if not keep.exists():
            keep.write_text("", encoding="utf-8")
        created.append(path)
        logger.debug("Memory layout: ensured %s (%s)", agent_id, path)
    return created
