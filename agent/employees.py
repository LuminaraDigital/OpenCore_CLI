"""Lightweight AI employee manager (no Paperclip required).

Employees are defined in ``~/.opencore/employees.yaml``. The CEO (main agent)
delegates via ``EmployeeManager.delegate_to()`` or ``opencore employees ask``.
"""

from __future__ import annotations

import logging
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml

from hermes_constants import display_hermes_home, get_hermes_home

logger = logging.getLogger(__name__)

EMPLOYEES_FILENAME = "employees.yaml"
_REPO_EXAMPLE = Path(__file__).resolve().parent.parent / "employees.yaml.example"

# Map employee ``name`` → memory subdirectory under agents/
_MEMORY_DIR_ALIASES = {
    "lead-gen-specialist": "lead-gen-specialist",
    "sales-coach": "sales-coach",
    "seo-specialist": "seo-specialist",
    "ads-manager": "ads-manager",
    "analytics-analyst": "analytics-analyst",
    "content-strategist": "content-strategist",
    "content-publisher": "content-publisher",
    "marketing-manager": "marketing-manager",
    # Legacy / non-marketing employees (optional installs)
    "shopify-dev": "shopify-dev",
    "web3-engineer": "web3-engineer",
}


@dataclass
class Employee:
    name: str
    role: str = ""
    model: str = ""
    budget_usd_month: float = 10.0
    soul: str = ""
    enabled: bool = True
    skills: List[str] = field(default_factory=list)
    toolsets: List[str] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)

    @property
    def memory_dir_name(self) -> str:
        return str(self.extra.get("memory_dir") or _MEMORY_DIR_ALIASES.get(self.name, self.name))


def employees_yaml_path(home: Optional[Path] = None) -> Path:
    return (home or get_hermes_home()) / EMPLOYEES_FILENAME


def ensure_employees_file(home: Optional[Path] = None) -> Path:
    """Copy example employees.yaml on first run if missing."""
    dest = employees_yaml_path(home)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists() and _REPO_EXAMPLE.is_file():
        dest.write_text(_REPO_EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8")
    return dest


def ensure_employee_memory_dirs(employees: List[Employee], home: Optional[Path] = None) -> None:
    root = home or get_hermes_home()
    for emp in employees:
        path = root / "agents" / emp.memory_dir_name / "memories"
        path.mkdir(parents=True, exist_ok=True)
        keep = path / ".gitkeep"
        if not keep.exists():
            keep.write_text("", encoding="utf-8")


def _parse_model_spec(spec: str) -> Tuple[Optional[str], str]:
    """Parse ``provider/model`` or ``provider/org/model``."""
    text = (spec or "").strip()
    if not text:
        return None, ""
    if "/" not in text:
        return None, text
    parts = text.split("/")
    if len(parts) >= 3:
        return parts[0], "/".join(parts[1:])
    return parts[0], parts[1]


def _month_start_iso() -> str:
    now = datetime.now(timezone.utc)
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0).isoformat()


def _parse_skills_field(raw: Any) -> List[str]:
    if raw is None:
        return []
    if isinstance(raw, list):
        return [str(s).strip() for s in raw if str(s).strip()]
    if isinstance(raw, str):
        return [p.strip() for p in raw.split(",") if p.strip()]
    return []


def _parse_toolsets_field(raw: Any) -> List[str]:
    return _parse_skills_field(raw)


def _extract_published_url(text: str) -> Optional[str]:
    """Best-effort URL from employee output (Ghost post, published link)."""
    if not text:
        return None
    patterns = [
        r"https?://[^\s\)\]\"']+/[^\s\)\]\"']*",
        r"published[_ ]?url[:\s]+<?(https?://[^\s>]+)>?",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            url = m.group(1) if m.lastindex else m.group(0)
            return url.rstrip(".,;)")
    return None


_DEFAULT_EMPLOYEE_TOOLSETS = ["terminal", "file", "web", "search"]
_CONTENT_PUBLISHER_TOOLSETS = ["file", "web", "search", "skills"]


class EmployeeManager:
    """Load YAML employees and run delegated tasks via in-process AIAgent."""

    def __init__(self, home: Optional[Path] = None) -> None:
        self.home = home or get_hermes_home()
        self._employees: Dict[str, Employee] = {}

    def load_employees(self, *, install_template: bool = True) -> List[Employee]:
        if install_template:
            ensure_employees_file(self.home)
        path = employees_yaml_path(self.home)
        if not path.is_file():
            self._employees = {}
            return []
        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except UnicodeDecodeError:
            raw = yaml.safe_load(path.read_text(encoding="latin-1")) or {}
        items = raw.get("employees") if isinstance(raw, dict) else raw
        if not isinstance(items, list):
            self._employees = {}
            return []

        employees: List[Employee] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).strip()
            if not name:
                continue
            emp = Employee(
                name=name,
                role=str(item.get("role", "")).strip(),
                model=str(item.get("model", "")).strip(),
                budget_usd_month=float(item.get("budget_usd_month", 10.0) or 10.0),
                soul=str(item.get("soul", "")).strip(),
                enabled=bool(item.get("enabled", True)),
                skills=_parse_skills_field(item.get("skills")),
                toolsets=_parse_toolsets_field(item.get("toolsets")),
                extra={
                    k: v
                    for k, v in item.items()
                    if k
                    not in {
                        "name",
                        "role",
                        "model",
                        "budget_usd_month",
                        "soul",
                        "enabled",
                        "skills",
                        "toolsets",
                    }
                },
            )
            employees.append(emp)
            self._employees[name] = emp

        ensure_employee_memory_dirs(employees, self.home)
        return employees

    def get_employee(self, name: str) -> Optional[Employee]:
        if not self._employees:
            self.load_employees()
        return self._employees.get(name)

    def list_employees(self) -> List[Dict[str, Any]]:
        if not self._employees:
            self.load_employees()
        rows: List[Dict[str, Any]] = []
        for emp in sorted(self._employees.values(), key=lambda e: e.name):
            usage = self.get_budget_usage(emp.name)
            budget = float(emp.budget_usd_month or 0.0)
            rows.append(
                {
                    "name": emp.name,
                    "role": emp.role,
                    "model": emp.model,
                    "enabled": emp.enabled,
                    "budget_usd_month": budget,
                    "spent_usd_month": usage,
                    "remaining_usd": max(0.0, budget - usage),
                    "under_budget": self.check_budget(emp.name),
                    "memory_dir": str(
                        self.home / "agents" / emp.memory_dir_name / "memories"
                    ),
                }
            )
        return rows

    def get_budget_usage(self, employee_name: str) -> float:
        """USD spent this calendar month (from Task Brain ``agent_name``)."""
        try:
            from agent.task_brain import get_task_brain

            brain = get_task_brain()
            return brain.sum_cost_for_agent(employee_name, since_iso=_month_start_iso())
        except Exception as exc:
            logger.debug("TaskBrain budget lookup failed: %s", exc)
            return 0.0

    def check_budget(self, employee_name: str) -> bool:
        emp = self.get_employee(employee_name)
        if not emp or not emp.enabled:
            return False
        return self.get_budget_usage(employee_name) < float(emp.budget_usd_month or 0.0)

    def delegate_to(self, employee_name: str, task: str) -> Dict[str, Any]:
        """Run a task as the named employee; returns result dict."""
        emp = self.get_employee(employee_name)
        if not emp:
            return {"success": False, "error": f"Unknown employee: {employee_name}"}
        if not emp.enabled:
            return {"success": False, "error": f"Employee '{employee_name}' is disabled."}
        if not self.check_budget(employee_name):
            return {
                "success": False,
                "error": (
                    f"Employee '{employee_name}' exceeded monthly budget "
                    f"(${emp.budget_usd_month:.2f})."
                ),
            }

        task = str(task or "").strip()
        if not task:
            return {"success": False, "error": "Task text is required."}

        provider, model = _parse_model_spec(emp.model)
        system = self._build_employee_system_prompt(emp)

        task_id = None
        try:
            from agent.task_brain import get_task_brain

            brain = get_task_brain()
            task_id = brain.register_task(
                "subagent",
                f"{employee_name}: {task[:60]}",
                agent_name=employee_name,
            )
            brain.start_task(task_id)
        except Exception:
            pass

        try:
            from run_agent import AIAgent

            toolsets = self._resolve_toolsets(emp)
            agent = AIAgent(
                model=model or "",
                provider=provider,
                quiet_mode=True,
                skip_memory=True,
                ephemeral_system_prompt=system,
                platform="employee",
                session_id=f"employee_{employee_name}_{uuid.uuid4().hex[:8]}",
                enabled_toolsets=toolsets,
                max_iterations=40,
            )
            result = agent.run_conversation(task)
            response = result.get("final_response") or ""
            cost = float(
                result.get("estimated_cost_usd")
                or getattr(agent, "session_estimated_cost_usd", 0.0)
                or 0.0
            )
            ok = bool(response) and not result.get("interrupted")
            published_url = _extract_published_url(response)

            if ok and published_url:
                self._append_employee_publish_log(emp, published_url, task)

            if task_id:
                try:
                    from agent.task_brain import get_task_brain

                    brain = get_task_brain()
                    if ok:
                        brain.complete_task(
                            task_id,
                            result={
                                "response_preview": str(response)[:2000],
                                "published_url": published_url,
                                "employee": employee_name,
                            },
                            cost_usd=cost,
                        )
                    else:
                        brain.fail_task(task_id, "Employee run failed or interrupted")
                except Exception:
                    pass

            if ok and cost > 0:
                try:
                    from services.employee_budget import attribute_delegate_spend

                    attribute_delegate_spend(
                        employee_name,
                        cost,
                        f"delegate:{task_id or employee_name}",
                    )
                except Exception as exc:
                    logger.debug("Delegate spend attribution skipped: %s", exc)

            return {
                "success": ok,
                "employee": employee_name,
                "response": response,
                "cost_usd": cost,
                "model": emp.model,
                "task_id": task_id,
                "published_url": published_url,
            }
        except Exception as exc:
            if task_id:
                try:
                    from agent.task_brain import get_task_brain

                    get_task_brain().fail_task(task_id, str(exc))
                except Exception:
                    pass
            logger.exception("Employee delegation failed for %s", employee_name)
            return {"success": False, "error": str(exc), "employee": employee_name}

    def _resolve_toolsets(self, emp: Employee) -> List[str]:
        if emp.toolsets:
            return list(emp.toolsets)
        if emp.name == "content-publisher":
            return list(_CONTENT_PUBLISHER_TOOLSETS)
        if emp.skills:
            base = list(_DEFAULT_EMPLOYEE_TOOLSETS)
            if "skills" not in base:
                base.append("skills")
            return base
        return list(_DEFAULT_EMPLOYEE_TOOLSETS)

    def _append_employee_publish_log(
        self, emp: Employee, url: str, task: str
    ) -> None:
        mem = self.home / "agents" / emp.memory_dir_name / "memories" / "MEMORY.md"
        mem.parent.mkdir(parents=True, exist_ok=True)
        date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        line = f"### [{date}] Published: {url} — {task[:120]}"
        if mem.is_file():
            text = mem.read_text(encoding="utf-8")
            text = text.rstrip() + "\n" + line + "\n"
        else:
            text = f"# {emp.name} memory\n\n{line}\n"
        mem.write_text(text, encoding="utf-8")

    def _build_employee_system_prompt(self, emp: Employee) -> str:
        lines = [
            f"You are {emp.name}, a specialist employee at Luminara Digital.",
            f"Your role: {emp.role}",
        ]
        if emp.soul:
            lines.append(emp.soul)
        skill_block = self._load_employee_skills_block(emp)
        if skill_block:
            lines.append(skill_block)
        lines.append(
            "Complete only the assigned task. Be concise. Return actionable output "
            "the CEO can forward to the user."
        )
        if emp.name == "content-publisher" or "ghost-publisher" in (emp.skills or []):
            lines.append(
                "When you publish to Ghost, end your reply with a line: "
                "Published URL: https://..."
            )
        return "\n\n".join(lines)

    def _load_employee_skills_block(self, emp: Employee) -> str:
        if not emp.skills:
            return ""
        parts: List[str] = ["## Loaded skills (follow these procedures)"]
        for skill_name in emp.skills:
            try:
                from agent.skill_commands import _load_skill_payload

                loaded = _load_skill_payload(skill_name)
                if not loaded:
                    parts.append(f"\n### {skill_name}\n(skill not found — use skills_list)")
                    continue
                payload, _dir, display = loaded
                content = str(payload.get("content") or "")[:12000]
                parts.append(f"\n### {display}\n{content}")
            except Exception as exc:
                parts.append(f"\n### {skill_name}\n(load failed: {exc})")
        return "\n".join(parts)

    def save_employees(self, employees: List[Employee]) -> None:
        payload = {
            "employees": [
                {
                    "name": e.name,
                    "role": e.role,
                    "model": e.model,
                    "budget_usd_month": e.budget_usd_month,
                    "soul": e.soul,
                    "enabled": e.enabled,
                    **({"skills": e.skills} if e.skills else {}),
                    **({"toolsets": e.toolsets} if e.toolsets else {}),
                    **e.extra,
                }
                for e in employees
            ]
        }
        path = ensure_employees_file(self.home)
        path.write_text(
            yaml.safe_dump(payload, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )
        self._employees = {e.name: e for e in employees}

    def hire_employee(
        self,
        name: str,
        *,
        role: str = "",
        model: str = "groq/llama-3.3-70b",
        budget_usd_month: float = 10.0,
        soul: str = "",
    ) -> Employee:
        if not _VALID_EMPLOYEE_NAME.match(name):
            raise ValueError(
                "Employee name must be lowercase letters, digits, hyphens (e.g. seo-specialist)."
            )
        if not self._employees:
            self.load_employees()
        if name in self._employees:
            raise ValueError(f"Employee '{name}' already exists.")
        emp = Employee(
            name=name,
            role=role,
            model=model,
            budget_usd_month=budget_usd_month,
            soul=soul,
            enabled=True,
        )
        employees = list(self._employees.values()) + [emp]
        self.save_employees(employees)
        ensure_employee_memory_dirs([emp], self.home)
        return emp

    def fire_employee(self, name: str) -> bool:
        if not self._employees:
            self.load_employees()
        emp = self._employees.get(name)
        if not emp:
            return False
        emp.enabled = False
        self.save_employees(list(self._employees.values()))
        return True


_VALID_EMPLOYEE_NAME = re.compile(r"^[a-z][a-z0-9-]*$")


def get_employee_manager() -> EmployeeManager:
    return EmployeeManager()
