"""Git worktree isolation for dev / website kanban tasks."""

from __future__ import annotations

import logging
import subprocess
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class WorktreeManager:
  def __init__(self, repo_path: Path) -> None:
    self.repo_path = repo_path.resolve()
    self.worktrees_root = self.repo_path / ".worktrees"

  def setup_worktree(
    self,
    task_id: str,
    branch_name: Optional[str] = None,
  ) -> str:
    """Create worktree at .worktrees/<task_id>/ and return absolute path."""
    self.worktrees_root.mkdir(parents=True, exist_ok=True)
    branch = branch_name or f"kanban/{task_id}"
    dest = self.worktrees_root / task_id
    if dest.exists():
      return str(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
      ["git", "worktree", "add", "-B", branch, str(dest)],
      cwd=self.repo_path,
      check=True,
      capture_output=True,
      text=True,
    )
    logger.info("Created worktree %s on branch %s", dest, branch)
    return str(dest.resolve())

  def cleanup_worktree(self, task_id: str, *, remove_branch: bool = False) -> None:
    dest = self.worktrees_root / task_id
    if not dest.exists():
      return
    try:
      subprocess.run(
        ["git", "worktree", "remove", "--force", str(dest)],
        cwd=self.repo_path,
        check=False,
        capture_output=True,
        text=True,
      )
    except Exception as exc:
      logger.warning("worktree remove failed for %s: %s", task_id, exc)
    if remove_branch:
      branch = f"kanban/{task_id}"
      subprocess.run(
        ["git", "branch", "-D", branch],
        cwd=self.repo_path,
        check=False,
        capture_output=True,
        text=True,
      )
