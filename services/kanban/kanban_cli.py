"""Subprocess bridge to ``luminara kanban`` / ``hermes kanban`` CLI."""

from __future__ import annotations

import logging
import os
import subprocess
import sys
from typing import List, Optional

from hermes_constants import get_hermes_home

logger = logging.getLogger(__name__)


def run_kanban(
    *args: str,
    board: Optional[str] = None,
    timeout: float = 120.0,
) -> subprocess.CompletedProcess:
    """Run a kanban subcommand via the in-tree CLI module."""
    cmd: List[str] = [sys.executable, "-m", "hermes_cli.main", "kanban"]
    if board:
        cmd.extend(["--board", board])
    cmd.extend(args)

    env = os.environ.copy()
    home = str(get_hermes_home())
    env["HERMES_HOME"] = home
    env.setdefault("LUMINARA_HOME", home)
    if board:
        env["HERMES_KANBAN_BOARD"] = board

    logger.debug("kanban CLI: %s", " ".join(cmd))
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        env=env,
    )
