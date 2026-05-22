"""Obsidian vault bridge (hermes-kanban @ localhost:27124)."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import httpx

from services.kanban.luminara_config import (
    DEFAULT_BOARD_SLUG,
    OBSIDIAN_BRIDGE_PORT,
    OBSIDIAN_VAULT,
)

logger = logging.getLogger(__name__)

BASE = f"http://127.0.0.1:{OBSIDIAN_BRIDGE_PORT}"
KANBAN_VAULT_SUBDIR = "Kanban"


@dataclass
class DueCard:
    task_id: str
    title: str
    due_at: Optional[str] = None


@dataclass
class VelocityReport:
    markdown: str
    completed_count: int = 0


class ObsidianKanbanBridge:
    def __init__(self, port: int = OBSIDIAN_BRIDGE_PORT) -> None:
        self.base = f"http://127.0.0.1:{port}"
        self.vault = OBSIDIAN_VAULT

    def is_available(self) -> bool:
        try:
            r = httpx.get(f"{self.base}/health", timeout=2.0)
            return r.status_code == 200
        except Exception:
            return False

    def sync_board_to_obsidian(self, board_slug: str) -> Dict[str, Any]:
        try:
            r = httpx.post(
                f"{self.base}/sync",
                json={
                    "board": board_slug,
                    "vault": str(self.vault),
                    "subdir": KANBAN_VAULT_SUBDIR,
                },
                timeout=60.0,
            )
            if r.status_code == 200:
                return r.json()
        except Exception as exc:
            logger.debug("Obsidian sync failed: %s", exc)
        return {"status": "offline", "message": "hermes-kanban bridge not running"}

    def pull_board_from_obsidian(self, board_slug: str) -> Dict[str, Any]:
        try:
            r = httpx.post(
                f"{self.base}/pull",
                json={"board": board_slug, "vault": str(self.vault)},
                timeout=60.0,
            )
            if r.status_code == 200:
                return r.json()
        except Exception as exc:
            logger.debug("Obsidian pull failed: %s", exc)
        return {"status": "offline"}

    def create_template(self, template_name: str, board_title: str) -> Dict[str, Any]:
        try:
            r = httpx.post(
                f"{self.base}/templates",
                json={"name": template_name, "title": board_title},
                timeout=15.0,
            )
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
        return {"status": "offline"}

    def run_standup(self, board_id: str) -> str:
        try:
            r = httpx.post(
                f"{self.base}/ritual/standup",
                json={"board": board_id},
                timeout=30.0,
            )
            if r.status_code == 200:
                data = r.json()
                return data.get("markdown") or data.get("summary") or str(data)
        except Exception:
            pass
        return "Obsidian bridge offline — use POST /kanban/rituals/standup instead."

    def run_velocity(self, board_id: str) -> VelocityReport:
        try:
            r = httpx.post(
                f"{self.base}/ritual/velocity",
                json={"board": board_id},
                timeout=30.0,
            )
            if r.status_code == 200:
                data = r.json()
                return VelocityReport(
                    markdown=data.get("markdown", ""),
                    completed_count=int(data.get("completed_count", 0)),
                )
        except Exception:
            pass
        return VelocityReport(markdown="Bridge offline", completed_count=0)

    def check_due(self) -> List[DueCard]:
        try:
            r = httpx.get(f"{self.base}/notify/due", timeout=5.0)
            if r.status_code == 200:
                items = r.json().get("cards") or r.json()
                return [
                    DueCard(
                        task_id=c.get("id", ""),
                        title=c.get("title", ""),
                        due_at=c.get("due_at"),
                    )
                    for c in items
                ]
        except Exception:
            pass
        return []


_bridge: Optional[ObsidianKanbanBridge] = None


def get_bridge() -> ObsidianKanbanBridge:
    global _bridge
    if _bridge is None:
        _bridge = ObsidianKanbanBridge()
    return _bridge


def bridge_status() -> Dict[str, Any]:
    b = get_bridge()
    return {
        "running": b.is_available(),
        "port": OBSIDIAN_BRIDGE_PORT,
        "vault": str(OBSIDIAN_VAULT),
        "kanban_path": str(OBSIDIAN_VAULT / KANBAN_VAULT_SUBDIR),
    }


def sync_to_obsidian(board: str = DEFAULT_BOARD_SLUG) -> Dict[str, Any]:
    return get_bridge().sync_board_to_obsidian(board)


def pull_from_obsidian(board: str = DEFAULT_BOARD_SLUG) -> Dict[str, Any]:
    return get_bridge().pull_board_from_obsidian(board)
