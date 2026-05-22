"""SOUL.md / IDENTITY.md — persistent evolving agent identity files."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from agent.employees import Employee, EmployeeManager, ensure_employees_file, get_employee_manager
from hermes_constants import get_hermes_home

from services.swarms.luminara_swarm_config import agents_dir

EMPLOYEE_NAMES = [
    "lead-gen-specialist",
    "sales-coach",
    "seo-specialist",
    "ads-manager",
    "analytics-analyst",
    "content-strategist",
    "marketing-manager",
]


def agent_home(employee_name: str) -> Path:
    return agents_dir() / employee_name


def soul_path(employee_name: str) -> Path:
    return agent_home(employee_name) / "SOUL.md"


def identity_path(employee_name: str) -> Path:
    return agent_home(employee_name) / "IDENTITY.md"


def ensure_agent_identities(home: Optional[Path] = None) -> None:
    """Bootstrap SOUL.md + IDENTITY.md for all marketing employees."""
    ensure_employees_file(home)
    mgr = EmployeeManager(home) if home else get_employee_manager()
    employees = mgr.load_employees()
    by_name = {e.name: e for e in employees}

    for name in EMPLOYEE_NAMES:
        emp = by_name.get(name)
        if not emp:
            continue
        _write_identity_files(name, emp)


def _write_identity_files(name: str, emp: Employee) -> None:
    home = agent_home(name)
    home.mkdir(parents=True, exist_ok=True)
    (home / "memories").mkdir(exist_ok=True)

    soul = soul_path(name)
    if not soul.is_file():
        soul.write_text(_soul_template(name, emp), encoding="utf-8")

    ident = identity_path(name)
    if not ident.is_file():
        ident.write_text(
            f"# IDENTITY — {name}\n\n"
            f"**Role:** {emp.role}\n\n"
            f"**Model preference:** {emp.model or 'luminara-brain-balanced'}\n\n"
            f"Persistent agent directory: `{home}`\n",
            encoding="utf-8",
        )


def _soul_template(name: str, emp: Employee) -> str:
    display = name.replace("-", " ").title()
    return f"""# SOUL — {display}

## Core Identity

{emp.soul.strip()}

## Learned Patterns

_(Appended automatically after each swarm session.)_

## Known Pitfalls

## Performance Notes

"""


def load_soul(employee_name: str) -> str:
    ensure_agent_identities()
    path = soul_path(employee_name)
    if path.is_file():
        return path.read_text(encoding="utf-8")
    return f"You are the {employee_name} specialist for Luminara Digital."


def append_learning(employee_name: str, lesson: str, *, section: str = "Learned Patterns") -> None:
    ensure_agent_identities()
    path = soul_path(employee_name)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    line = f"- [{stamp}] {lesson}\n"
    text = path.read_text(encoding="utf-8") if path.is_file() else _soul_template(
        employee_name,
        Employee(name=employee_name, soul=""),
    )
    if f"## {section}" in text:
        text = text.replace(f"## {section}\n", f"## {section}\n{line}", 1)
    else:
        text += f"\n## {section}\n{line}"
    path.write_text(text, encoding="utf-8")


def append_pitfall(employee_name: str, pitfall: str) -> None:
    append_learning(employee_name, pitfall, section="Known Pitfalls")
