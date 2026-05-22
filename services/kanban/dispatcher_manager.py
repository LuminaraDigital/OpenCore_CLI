"""Dispatcher lifecycle for Luminara Desktop."""

from __future__ import annotations

import logging
import os
import signal
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from hermes_constants import get_hermes_home

from services.kanban.kanban_cli import run_kanban
from services.kanban.luminara_config import DEFAULT_BOARD_SLUG

logger = logging.getLogger(__name__)

_PID_FILE = "kanban-dispatcher.pid"
_SESSION_CLAIMED = 0
_SESSION_START: Optional[float] = None


@dataclass
class DispatcherStatus:
    running: bool
    pid: Optional[int] = None
    uptime_seconds: Optional[float] = None
    last_tick: Optional[float] = None
    tasks_claimed_session: int = 0
    zombie_count_reclaimed: int = 0
    board: str = DEFAULT_BOARD_SLUG
    message: str = ""
    heartbeat_running: int = 0
    heartbeat_warned: int = 0
    heartbeat_escalated: int = 0
    heartbeat_check_interval_seconds: int = 300


class DispatcherManager:
    def __init__(self, board: str = DEFAULT_BOARD_SLUG) -> None:
        self.board = board
        self._proc: Optional[subprocess.Popen] = None

    def _pid_path(self) -> Path:
        return get_hermes_home() / "kanban" / _PID_FILE

    def _read_pid(self) -> Optional[int]:
        path = self._pid_path()
        if not path.is_file():
            return None
        try:
            return int(path.read_text(encoding="utf-8").strip())
        except ValueError:
            return None

    def _write_pid(self, pid: int) -> None:
        path = self._pid_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(str(pid), encoding="utf-8")

    def _clear_pid(self) -> None:
        path = self._pid_path()
        if path.is_file():
            path.unlink(missing_ok=True)

    def _pid_alive(self, pid: int) -> bool:
        if pid <= 0:
            return False
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    def is_running(self) -> bool:
        pid = self._read_pid()
        if pid and self._pid_alive(pid):
            return True
        if self._proc and self._proc.poll() is None:
            return True
        return False

    def get_status(self) -> DispatcherStatus:
        global _SESSION_START, _SESSION_CLAIMED
        pid = self._read_pid()
        if self._proc and self._proc.poll() is None:
            pid = self._proc.pid
        running = bool(pid and self._pid_alive(pid))
        uptime = None
        if running and _SESSION_START:
            uptime = time.time() - _SESSION_START
        hb: dict = {}
        try:
            from services.kanban.heartbeat_monitor import check_running_tasks

            hb = check_running_tasks(self.board) or {}
        except Exception:
            hb = {}

        return DispatcherStatus(
            running=running,
            pid=pid if running else None,
            uptime_seconds=uptime,
            last_tick=None,
            tasks_claimed_session=_SESSION_CLAIMED,
            board=self.board,
            message="dispatcher active" if running else "dispatcher stopped",
            heartbeat_running=int(hb.get("running") or 0),
            heartbeat_warned=int(hb.get("warned") or 0),
            heartbeat_escalated=int(hb.get("escalated") or 0),
        )

    def start(self, *, interval: float = 60.0) -> DispatcherStatus:
        global _SESSION_START
        if self.is_running():
            return self.get_status()

        env = os.environ.copy()
        env["HERMES_HOME"] = str(get_hermes_home())
        env["HERMES_KANBAN_BOARD"] = self.board

        # Long-lived dispatch loop in subprocess
        code = (
            "import time; "
            "from hermes_cli import kanban_db as kb; "
            f"board={self.board!r}; "
            f"interval={interval}; "
            "kb.init_db(board=board); "
            "while True: "
            "  conn = kb.connect(board=board); "
            "  try: kb.dispatch_once(conn, board=board); "
            "  finally: conn.close(); "
            "  time.sleep(interval)"
        )
        self._proc = subprocess.Popen(
            [sys.executable, "-c", code],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        self._write_pid(self._proc.pid)
        _SESSION_START = time.time()
        logger.info("Started kanban dispatcher pid=%s board=%s", self._proc.pid, self.board)
        return self.get_status()

    def stop(self) -> DispatcherStatus:
        pid = self._read_pid()
        if pid and self._pid_alive(pid):
            try:
                if sys.platform == "win32":
                    subprocess.run(
                        ["taskkill", "/PID", str(pid), "/F"],
                        capture_output=True,
                    )
                else:
                    os.kill(pid, signal.SIGTERM)
            except OSError as exc:
                logger.warning("Stop dispatcher failed: %s", exc)
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()
        self._proc = None
        self._clear_pid()
        return self.get_status()

    def manual_tick(self) -> dict:
        global _SESSION_CLAIMED
        from hermes_cli import kanban_db as kb

        kb.init_db(board=self.board)
        conn = kb.connect(board=self.board)
        try:
            result = kb.dispatch_once(conn, board=self.board)
        finally:
            conn.close()
        claimed = getattr(result, "claimed", None)
        if claimed is None and isinstance(result, dict):
            claimed = result.get("claimed", 0)
        _SESSION_CLAIMED += int(claimed or 0)
        spend: dict = {}
        try:
            from services.employee_budget import attribute_kanban_completions

            spend = attribute_kanban_completions(self.board)
        except Exception:
            pass
        return {
            "claimed": claimed,
            "promoted": getattr(result, "promoted", None),
            "reclaimed": getattr(result, "reclaimed", None),
            "spend_attribution": spend,
        }


_dispatcher: Optional[DispatcherManager] = None


def get_dispatcher() -> DispatcherManager:
    global _dispatcher
    if _dispatcher is None:
        _dispatcher = DispatcherManager()
    return _dispatcher
