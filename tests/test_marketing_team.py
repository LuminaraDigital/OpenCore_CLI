"""Marketing team employees — load, budgets, delegation, memory paths."""

from __future__ import annotations

from pathlib import Path
from unittest import mock

import pytest
import yaml

from agent.employees import EmployeeManager, _parse_model_spec

REPO_ROOT = Path(__file__).resolve().parents[1]
MARKETING_TEMPLATE = REPO_ROOT / "employees.yaml.example"

MARKETING_NAMES = frozenset(
    {
        "lead-gen-specialist",
        "sales-coach",
        "seo-specialist",
        "ads-manager",
        "analytics-analyst",
        "content-strategist",
        "marketing-manager",
    }
)


@pytest.fixture
def marketing_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / ".luminara"))
    home = tmp_path / ".luminara"
    home.mkdir()
    return home


def _install_marketing_yaml(home: Path) -> None:
    text = MARKETING_TEMPLATE.read_text(encoding="utf-8")
    (home / "employees.yaml").write_text(text, encoding="utf-8")


def test_marketing_template_has_seven_employees():
    data = yaml.safe_load(MARKETING_TEMPLATE.read_text(encoding="utf-8"))
    names = {e["name"] for e in data["employees"]}
    assert names == MARKETING_NAMES


@pytest.mark.parametrize(
    "name,model,budget",
    [
        ("lead-gen-specialist", "groq/llama-3.3-70b", 20.0),
        ("sales-coach", "groq/llama-3.3-70b", 15.0),
        ("ads-manager", "openrouter/anthropic/claude-sonnet-4", 25.0),
        ("content-strategist", "openrouter/anthropic/claude-sonnet-4", 20.0),
        ("marketing-manager", "groq/llama-3.3-70b", 10.0),
    ],
)
def test_marketing_employee_models_and_budgets(name, model, budget):
    data = yaml.safe_load(MARKETING_TEMPLATE.read_text(encoding="utf-8"))
    row = next(e for e in data["employees"] if e["name"] == name)
    assert row["model"] == model
    assert row["budget_usd_month"] == budget
    provider, mid = _parse_model_spec(model)
    assert provider in ("groq", "openrouter")
    assert mid


def test_load_marketing_team_creates_memory_dirs(marketing_home):
    _install_marketing_yaml(marketing_home)
    mgr = EmployeeManager(marketing_home)
    loaded = mgr.load_employees(install_template=False)
    assert len(loaded) == 7
    for emp in loaded:
        mem = marketing_home / "agents" / emp.name / "memories"
        assert mem.is_dir(), f"missing memory dir for {emp.name}"


def test_marketing_souls_non_empty(marketing_home):
    _install_marketing_yaml(marketing_home)
    mgr = EmployeeManager(marketing_home)
    for emp in mgr.load_employees(install_template=False):
        assert len(emp.soul) > 100, emp.name
        assert "Luminara Digital" in emp.soul


def test_delegate_success_injects_soul(marketing_home, monkeypatch):
    _install_marketing_yaml(marketing_home)
    mgr = EmployeeManager(marketing_home)
    mgr.load_employees(install_template=False)

    captured: dict = {}

    class FakeAgent:
        def __init__(self, **kwargs):
            captured.update(kwargs)

        def run_conversation(self, message):
            assert "score this reply" in message
            return {
                "final_response": "Score: 82/100 hot",
                "estimated_cost_usd": 0.02,
            }

    monkeypatch.setattr("run_agent.AIAgent", FakeAgent)
    monkeypatch.setattr(
        "agent.task_brain.get_task_brain",
        lambda: type(
            "B",
            (),
            {
                "register_task": lambda *a, **k: "t1",
                "start_task": lambda *a, **k: None,
                "complete_task": lambda *a, **k: None,
            },
        )(),
    )

    out = mgr.delegate_to("sales-coach", "score this reply")
    assert out["success"] is True
    assert out["employee"] == "sales-coach"
    assert "ephemeral_system_prompt" in captured
    prompt = captured["ephemeral_system_prompt"]
    assert "Sales Coach" in prompt
    assert "sales-coach" in prompt


def test_delegate_budget_blocked(marketing_home, monkeypatch):
    _install_marketing_yaml(marketing_home)
    mgr = EmployeeManager(marketing_home)
    mgr.load_employees(install_template=False)

    monkeypatch.setattr(
        "agent.task_brain.get_task_brain",
        lambda: type("B", (), {"sum_cost_for_agent": lambda *a, **k: 999.0})(),
    )
    out = mgr.delegate_to("analytics-analyst", "run report")
    assert out["success"] is False
    assert "budget" in out["error"].lower()
