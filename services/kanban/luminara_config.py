"""Luminara marketing-ops kanban conventions."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional, Tuple

from hermes_constants import get_hermes_home

DEFAULT_BOARD_SLUG = "luminara-marketing-ops"
OBSIDIAN_BRIDGE_PORT = int(os.environ.get("LUMINARA_KANBAN_OBSIDIAN_PORT", "27124"))
OBSIDIAN_VAULT = Path(
    os.environ.get(
        "LUMINARA_OBSIDIAN_VAULT",
        r"C:\Users\lumin\Desktop\Luminara_Digital",
    )
).expanduser()
OBSIDIAN_BRAIN = OBSIDIAN_VAULT / "Luminara_Brain"

MARKETING_ASSIGNEES = (
    "lead-gen-specialist",
    "sales-coach",
    "seo-specialist",
    "ads-manager",
    "analytics-analyst",
    "content-strategist",
    "marketing-manager",
)


def tenants_root() -> Path:
    return get_hermes_home() / "tenants"


def workspace_for(
    tenant: Optional[str],
    task_type: Optional[str] = None,
    *,
    workspace_kind: Optional[str] = None,
) -> Tuple[str, str]:
    """
    Return (workspace_kind, workspace_path) for a Luminara marketing task.

    task_type hints: lead_research, weekly_intel, email_draft, obsidian, dev
    """
    tid = (tenant or "default").strip() or "default"
    t = (task_type or "").lower()

    if t in ("obsidian", "brain", "kb"):
        return "dir", str(OBSIDIAN_BRAIN)
    if t in ("dev", "code", "worktree"):
        return "worktree", ""
    if t in ("weekly_intel", "weekly", "report", "intelligence"):
        return "dir", str(tenants_root() / tid / "reports")
    if t in ("email", "email_draft", "outreach"):
        return "dir", str(tenants_root() / tid / "outreach")
    if workspace_kind in ("worktree", "dir", "scratch"):
        if workspace_kind == "dir" and not t:
            return "dir", str(tenants_root() / tid / "leads")
        return workspace_kind, str(tenants_root() / tid / "leads")

    # default: lead research
    return "dir", str(tenants_root() / tid / "leads")
