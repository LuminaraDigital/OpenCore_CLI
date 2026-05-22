"""CLI for Luminara AI employees (``luminara employees`` / legacy ``hermes employees``)."""

from __future__ import annotations

import argparse
import sys
from typing import Optional

from hermes_constants import display_hermes_home

from agent.employees import EmployeeManager, ensure_employees_file


def build_parser(parent_subparsers: argparse._SubParsersAction) -> argparse.ArgumentParser:
    employees_parser = parent_subparsers.add_parser(
        "employees",
        help="AI employee org chart (YAML specialists + budgets)",
        description=(
            "Manage specialist agents defined in employees.yaml under your "
            "Luminara home directory. The CEO (main session) delegates work; "
            "each employee has its own model, soul, and monthly USD budget."
        ),
    )
    sub = employees_parser.add_subparsers(dest="employees_action", required=True)

    sub.add_parser("list", help="List configured employees")
    sub.add_parser("status", help="Show budget usage per employee")

    hire = sub.add_parser("hire", help="Interactively add a new employee")
    hire.add_argument("name", help="Slug name (e.g. data-analyst)")

    fire = sub.add_parser("fire", help="Disable an employee (does not delete YAML)")
    fire.add_argument("name", help="Employee name to disable")

    ask = sub.add_parser("ask", help="Delegate a task to one employee")
    ask.add_argument("name", help="Employee name")
    ask.add_argument("task", nargs=argparse.REMAINDER, help="Task text")

    return employees_parser


def _prompt(label: str, default: str = "") -> str:
    try:
        from prompt_toolkit import prompt as pt_prompt

        text = pt_prompt(f"{label}: ", default=default or "")
    except Exception:
        text = input(f"{label}{f' [{default}]' if default else ''}: ")
    return (text or default).strip()


def _print_table(rows: list[dict]) -> None:
    if not rows:
        print("No employees configured.")
        print(f"Copy employees.yaml.example to {display_hermes_home()}/employees.yaml")
        return
    headers = [
        ("name", 18),
        ("enabled", 7),
        ("model", 28),
        ("spent", 8),
        ("budget", 8),
        ("under", 5),
    ]
    line = " ".join(h[0].ljust(h[1]) for h in headers)
    print(line)
    print("-" * len(line))
    for row in rows:
        print(
            f"{row['name'][:18]:<18} "
            f"{'yes' if row['enabled'] else 'no':<7} "
            f"{(row.get('model') or '')[:28]:<28} "
            f"${row.get('spent_usd_month', 0):>6.2f} "
            f"${row.get('budget_usd_month', 0):>6.2f} "
            f"{'ok' if row.get('under_budget') else 'over':<5}"
        )


def employees_command(args: argparse.Namespace) -> int:
    mgr = EmployeeManager()
    action = getattr(args, "employees_action", None)

    if action == "list":
        rows = mgr.list_employees()
        if rows:
            print(f"Employees ({display_hermes_home()}/employees.yaml):\n")
        for row in rows:
            flag = "enabled" if row["enabled"] else "disabled"
            print(f"  {row['name']} [{flag}]")
            if row.get("role"):
                print(f"    role: {row['role']}")
            print(f"    model: {row.get('model') or '(default)'}")
            print(f"    memory: {row.get('memory_dir', '')}")
        if not rows:
            ensure_employees_file()
            print(f"\nInstalled template at {display_hermes_home()}/employees.yaml")
        return 0

    if action == "status":
        rows = mgr.list_employees()
        print(f"Budget status ({display_hermes_home()}):\n")
        _print_table(rows)
        return 0

    if action == "hire":
        name = args.name.strip()
        print(f"Creating employee '{name}' (Ctrl+C to cancel).\n")
        role = _prompt("Role description")
        model = _prompt("Model (provider/model)", "groq/llama-3.3-70b")
        budget_raw = _prompt("Monthly budget USD", "10")
        soul = _prompt("Soul / persona (optional)")
        try:
            budget = float(budget_raw)
        except ValueError:
            print("Invalid budget; using 10.0", file=sys.stderr)
            budget = 10.0
        try:
            emp = mgr.hire_employee(
                name,
                role=role,
                model=model,
                budget_usd_month=budget,
                soul=soul,
            )
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        print(f"Hired {emp.name} → {display_hermes_home()}/employees.yaml")
        return 0

    if action == "fire":
        if not mgr.fire_employee(args.name.strip()):
            print(f"Unknown employee: {args.name}", file=sys.stderr)
            return 1
        print(f"Disabled {args.name} (set enabled: false in YAML).")
        return 0

    if action == "ask":
        task = " ".join(args.task or []).strip()
        if not task:
            print("Usage: opencore employees ask <name> <task...>", file=sys.stderr)
            return 1
        result = mgr.delegate_to(args.name.strip(), task)
        if not result.get("success"):
            print(result.get("error") or "Delegation failed.", file=sys.stderr)
            return 1
        meta = []
        if result.get("task_id"):
            meta.append(f"task {result['task_id']}")
        cost = result.get("cost_usd")
        if cost is not None:
            meta.append(f"${float(cost):.4f}")
        if result.get("published_url"):
            meta.append(result["published_url"])
        if meta:
            print(f"[{' · '.join(meta)}]\n", file=sys.stderr)
        print(result.get("response") or "")
        return 0

    print("Unknown employees action.", file=sys.stderr)
    return 1
