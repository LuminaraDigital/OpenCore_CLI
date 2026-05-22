"""KanbanDB — Luminara wrapper over Hermes kanban SQLite."""

from __future__ import annotations

import sqlite3
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from hermes_cli import kanban_db as kb

from services.kanban.luminara_config import DEFAULT_BOARD_SLUG


def ensure_luminara_board() -> str:
    """Create and select the default Luminara marketing-ops board."""
    slug = DEFAULT_BOARD_SLUG
    if not kb.board_exists(slug):
        kb.create_board(
            slug,
            name="Luminara Marketing Ops",
            description="Agency marketing operations kanban",
            color="#C9A84C",
        )
    kb.set_current_board(slug)
    kb.init_db(board=slug)
    return slug


class KanbanDB:
    """Read/write access to a single kanban board."""

    def __init__(self, board: Optional[str] = None) -> None:
        self.board = board or ensure_luminara_board()

    def _read_conn(self) -> sqlite3.Connection:
        path = kb.kanban_db_path(board=self.board)
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        return conn

    def _write_conn(self) -> sqlite3.Connection:
        kb.init_db(board=self.board)
        conn = kb.connect(board=self.board)
        conn.row_factory = sqlite3.Row
        return conn

    def task_to_dict(self, task: kb.Task) -> Dict[str, Any]:
        d = asdict(task)
        d["board"] = self.board
        return d

    def get_tasks(
        self,
        *,
        status: Optional[str] = None,
        assignee: Optional[str] = None,
        tenant: Optional[str] = None,
        limit: int = 500,
    ) -> List[Dict[str, Any]]:
        with self._read_conn() as conn:
            tasks = kb.list_tasks(
                conn,
                status=status,
                assignee=assignee,
                tenant=tenant,
                limit=limit,
            )
            return [self.task_to_dict(t) for t in tasks]

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        with self._read_conn() as conn:
            task = kb.get_task(conn, task_id)
            return self.task_to_dict(task) if task else None

    def get_comments(self, task_id: str) -> List[Dict[str, Any]]:
        with self._read_conn() as conn:
            comments = kb.list_comments(conn, task_id)
            return [
                {
                    "id": c.id,
                    "task_id": c.task_id,
                    "author": c.author,
                    "body": c.body,
                    "created_at": c.created_at,
                }
                for c in comments
            ]

    def get_events(self, task_id: str) -> List[Dict[str, Any]]:
        with self._read_conn() as conn:
            events = kb.list_events(conn, task_id)
            return [
                {
                    "id": e.id,
                    "task_id": e.task_id,
                    "run_id": e.run_id,
                    "kind": e.kind,
                    "payload": e.payload,
                    "created_at": e.created_at,
                }
                for e in events
            ]

    def get_stats(self) -> Dict[str, Any]:
        with self._read_conn() as conn:
            stats = kb.board_stats(conn)
            stats["board"] = self.board
            stats["blocked_count"] = stats.get("by_status", {}).get("blocked", 0)
            return stats

    def create_task(
        self,
        *,
        title: str,
        body: Optional[str] = None,
        assignee: Optional[str] = None,
        priority: int = 0,
        tenant: Optional[str] = None,
        workspace_kind: str = "dir",
        workspace_path: Optional[str] = None,
        parent_ids: Optional[List[str]] = None,
        created_by: str = "luminara-desktop",
        triage: bool = False,
    ) -> str:
        conn = self._write_conn()
        try:
            return kb.create_task(
                conn,
                title=title,
                body=body,
                assignee=assignee,
                created_by=created_by,
                workspace_kind=workspace_kind,
                workspace_path=workspace_path,
                tenant=tenant,
                priority=priority,
                parents=parent_ids or [],
                triage=triage,
            )
        finally:
            conn.close()

    def add_comment(self, task_id: str, author: str, body: str) -> None:
        conn = self._write_conn()
        try:
            kb.add_comment(conn, task_id, author=author, body=body)
        finally:
            conn.close()

    def update_task_fields(
        self,
        task_id: str,
        *,
        title: Optional[str] = None,
        body: Optional[str] = None,
        priority: Optional[int] = None,
    ) -> bool:
        conn = self._write_conn()
        try:
            sets = []
            params: List[Any] = []
            if title is not None:
                sets.append("title = ?")
                params.append(title)
            if body is not None:
                sets.append("body = ?")
                params.append(body)
            if priority is not None:
                sets.append("priority = ?")
                params.append(priority)
            if not sets:
                return False
            params.append(task_id)
            with kb.write_txn(conn):
                cur = conn.execute(
                    f"UPDATE tasks SET {', '.join(sets)} WHERE id = ?",
                    params,
                )
                return cur.rowcount > 0
        finally:
            conn.close()

    def link_tasks(self, parent_id: str, child_id: str) -> None:
        conn = self._write_conn()
        try:
            kb.link_tasks(conn, parent_id, child_id)
        finally:
            conn.close()

    def unlink_tasks(self, parent_id: str, child_id: str) -> bool:
        conn = self._write_conn()
        try:
            return kb.unlink_tasks(conn, parent_id, child_id)
        finally:
            conn.close()

    def tail_worker_log(self, task_id: str, lines: int = 80) -> str:
        log_dir = kb.worker_logs_dir(board=self.board)
        candidates = sorted(log_dir.glob(f"*{task_id}*"))
        if not candidates:
            return ""
        path = candidates[-1]
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
            return "\n".join(text.splitlines()[-lines:])
        except OSError:
            return ""

    @staticmethod
    def list_all_boards() -> List[Dict[str, Any]]:
        ensure_luminara_board()
        return kb.list_boards()

    @staticmethod
    def create_board(slug: str, name: Optional[str] = None) -> Dict[str, Any]:
        return kb.create_board(slug, name=name or slug.replace("-", " ").title())
