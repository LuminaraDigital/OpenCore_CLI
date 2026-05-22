"""Append Ghost audience events to MEMORY.md § [Ghost Members]."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from hermes_constants import get_hermes_home

GHOST_MEMBERS_HEADER = "## [Ghost Members]"
GHOST_REVENUE_HEADER = "## [Ghost Revenue]"


def memory_md_path() -> Path:
    return get_hermes_home() / "memories" / "MEMORY.md"


def ensure_ghost_members_section(path: Path | None = None) -> Path:
    target = path or memory_md_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.is_file():
        target.write_text(
            "# Agent memory\n\n"
            f"{GHOST_MEMBERS_HEADER}\n",
            encoding="utf-8",
        )
        return target
    text = target.read_text(encoding="utf-8")
    if GHOST_MEMBERS_HEADER not in text:
        suffix = "\n" if text.endswith("\n") else "\n\n"
        target.write_text(text + suffix + f"{GHOST_MEMBERS_HEADER}\n", encoding="utf-8")
    return target


def append_ghost_member_line(line: str, *, path: Path | None = None) -> str:
    """Append one dated bullet under [Ghost Members]. Returns full line written."""
    target = ensure_ghost_members_section(path)
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    entry = f"### [{date}] {line.strip()}"
    text = target.read_text(encoding="utf-8")
    if GHOST_MEMBERS_HEADER in text:
        parts = text.split(GHOST_MEMBERS_HEADER, 1)
        head = parts[0].rstrip()
        tail = parts[1].lstrip("\n")
        new_tail = (entry + "\n") + (tail if tail else "")
        text = f"{head}\n\n{GHOST_MEMBERS_HEADER}\n{new_tail}"
    else:
        text = text.rstrip() + f"\n\n{GHOST_MEMBERS_HEADER}\n{entry}\n"
    target.write_text(text, encoding="utf-8")
    return entry


def ensure_ghost_revenue_section(path: Path | None = None) -> Path:
    target = ensure_ghost_members_section(path)
    text = target.read_text(encoding="utf-8")
    if GHOST_REVENUE_HEADER not in text:
        suffix = "\n" if text.endswith("\n") else "\n\n"
        target.write_text(text + suffix + f"{GHOST_REVENUE_HEADER}\n", encoding="utf-8")
    return target


def append_ghost_revenue_line(line: str, *, path: Path | None = None) -> str:
    """Append one dated bullet under [Ghost Revenue]."""
    target = ensure_ghost_revenue_section(path)
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    entry = f"### [{date}] {line.strip()}"
    text = target.read_text(encoding="utf-8")
    if GHOST_REVENUE_HEADER in text:
        parts = text.split(GHOST_REVENUE_HEADER, 1)
        head = parts[0].rstrip()
        tail = parts[1].lstrip("\n")
        new_tail = (entry + "\n") + (tail if tail else "")
        text = f"{head}\n\n{GHOST_REVENUE_HEADER}\n{new_tail}"
    else:
        text = text.rstrip() + f"\n\n{GHOST_REVENUE_HEADER}\n{entry}\n"
    target.write_text(text, encoding="utf-8")
    return entry
