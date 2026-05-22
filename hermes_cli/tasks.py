"""Task Brain CLI — list, show, and cancel tracked background tasks."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

PROJECT_ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

from hermes_cli.colors import Colors, color
from hermes_constants import display_hermes_home


def _brain():
    from agent.task_brain import get_task_brain

    return get_task_brain()


def _status_color(status: str) -> str:
    return {
        "pending": Colors.YELLOW,
        "running": Colors.CYAN,
        "completed": Colors.GREEN,
        "failed": Colors.RED,
        "cancelled": Colors.DIM,
    }.get(status, Colors.WHITE)


def tasks_list(status: Optional[str], task_type: Optional[str], limit: int) -> int:
    rows = _brain().list_tasks(status=status, task_type=task_type, limit=limit)
    if not rows:
        print(color("No tasks found.", Colors.DIM))
        print(
            color(
                f"Database: {display_hermes_home()}/opencore_tasks.db",
                Colors.DIM,
            )
        )
        return 0

    print()
    print(color("Luminara Task Brain", Colors.CYAN))
    print(color(f"  {display_hermes_home()}/opencore_tasks.db", Colors.DIM))
    print()

    for task in rows:
        tid = task.get("id", "?")
        short_id = tid[:8] if len(tid) >= 8 else tid
        st = task.get("status", "?")
        print(
            f"  {color(short_id, Colors.YELLOW)}  "
            f"{color(st, _status_color(st))}  "
            f"{task.get('type', '?')}  {task.get('name', '')}"
        )
        started = task.get("started_at") or task.get("created_at")
        if started:
            print(f"    since: {started}")
        if task.get("last_heartbeat"):
            print(f"    heartbeat: {task['last_heartbeat']}")
        if task.get("error"):
            print(f"    {color('error:', Colors.RED)} {task['error']}")
    print()
    return 0


def tasks_show(task_id: str) -> int:
    task = _brain().get_task(task_id)
    if not task:
        # Allow prefix match
        matches = [
            t
            for t in _brain().list_tasks(limit=500)
            if t["id"].startswith(task_id)
        ]
        if len(matches) == 1:
            task = matches[0]
        elif len(matches) > 1:
            print(color(f"Ambiguous task id prefix {task_id!r}:", Colors.YELLOW))
            for m in matches[:10]:
                print(f"  {m['id']}")
            return 1
        else:
            print(color(f"Task not found: {task_id}", Colors.RED))
            return 1

    print(json.dumps(task, indent=2, default=str))
    return 0


def tasks_cancel(task_id: str) -> int:
    brain = _brain()
    task = brain.get_task(task_id)
    if not task:
        matches = [
            t
            for t in brain.list_tasks(limit=500)
            if t["id"].startswith(task_id)
        ]
        if len(matches) == 1:
            task_id = matches[0]["id"]
        elif len(matches) > 1:
            print(color(f"Ambiguous task id prefix {task_id!r}", Colors.YELLOW))
            return 1
        else:
            print(color(f"Task not found: {task_id}", Colors.RED))
            return 1

    if not brain.cancel_task(task_id):
        current = brain.get_task(task_id)
        st = (current or {}).get("status", "?")
        print(
            color(
                f"Cannot cancel task in status {st!r} (only pending/running).",
                Colors.RED,
            )
        )
        return 1

    print(color(f"Cancelled task {task_id}", Colors.GREEN))
    return 0


def build_parser(parent_subparsers: argparse._SubParsersAction) -> argparse.ArgumentParser:
    tasks_parser = parent_subparsers.add_parser(
        "tasks",
        help="Luminara Task Brain — background task registry",
        description=(
            "List and inspect background work tracked by the Luminara Task Brain "
            "(cron jobs, subagents, background terminals, ACP sessions)."
        ),
    )
    sub = tasks_parser.add_subparsers(dest="tasks_command")

    p_list = sub.add_parser("list", aliases=["ls"], help="List tasks")
    p_list.add_argument(
        "--status",
        choices=["pending", "running", "completed", "failed", "cancelled"],
        help="Filter by status",
    )
    p_list.add_argument(
        "--type",
        dest="task_type",
        choices=["cron", "subagent", "background", "acp"],
        help="Filter by task type",
    )
    p_list.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Maximum rows to return (default: 20)",
    )

    p_show = sub.add_parser("show", help="Show one task (JSON)")
    p_show.add_argument("task_id", help="Task UUID (or unique prefix)")

    p_cancel = sub.add_parser("cancel", help="Cancel a pending or running task")
    p_cancel.add_argument("task_id", help="Task UUID (or unique prefix)")

    return tasks_parser


def tasks_command(args) -> int:
    subcmd = getattr(args, "tasks_command", None)
    if subcmd in {None, "list", "ls"}:
        return tasks_list(
            getattr(args, "status", None),
            getattr(args, "task_type", None),
            getattr(args, "limit", 20),
        )
    if subcmd == "show":
        return tasks_show(args.task_id)
    if subcmd == "cancel":
        return tasks_cancel(args.task_id)

    print("Usage: hermes tasks [list|show|cancel]")
    return 1
