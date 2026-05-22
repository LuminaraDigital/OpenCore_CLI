"""Tests for OpenCore employee manager."""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest
import yaml

from agent.employees import (
    Employee,
    EmployeeManager,
    _extract_published_url,
    _parse_model_spec,
    _parse_skills_field,
)


@pytest.fixture
def employees_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / ".opencore"))
    home = tmp_path / ".opencore"
    home.mkdir()
    return home


def _write_yaml(home: Path, employees: list) -> None:
    path = home / "employees.yaml"
    path.write_text(
        yaml.safe_dump({"employees": employees}, sort_keys=False),
        encoding="utf-8",
    )


def test_parse_model_spec():
    assert _parse_model_spec("groq/llama-3.3-70b") == ("groq", "llama-3.3-70b")
    assert _parse_model_spec("openrouter/anthropic/claude-sonnet-4") == (
        "openrouter",
        "anthropic/claude-sonnet-4",
    )
    assert _parse_model_spec("gpt-4o") == (None, "gpt-4o")


def test_load_employees(employees_home):
    _write_yaml(
        employees_home,
        [
            {
                "name": "seo-specialist",
                "role": "SEO",
                "model": "groq/llama-3.3-70b",
                "budget_usd_month": 5.0,
                "enabled": True,
            }
        ],
    )
    mgr = EmployeeManager(employees_home)
    loaded = mgr.load_employees(install_template=False)
    assert len(loaded) == 1
    assert loaded[0].name == "seo-specialist"
    assert (employees_home / "agents" / "seo-specialist" / "memories").is_dir()


def test_list_and_budget(employees_home, monkeypatch):
    _write_yaml(
        employees_home,
        [{"name": "a1", "budget_usd_month": 10.0, "enabled": True}],
    )
    mgr = EmployeeManager(employees_home)
    mgr.load_employees(install_template=False)

    class FakeBrain:
        def sum_cost_for_agent(self, agent_name, since_iso=None):
            return 3.5 if agent_name == "a1" else 0.0

    monkeypatch.setattr(
        "agent.task_brain.get_task_brain",
        lambda: FakeBrain(),
    )
    rows = mgr.list_employees()
    assert rows[0]["spent_usd_month"] == 3.5
    assert mgr.check_budget("a1") is True

    monkeypatch.setattr(
        "agent.task_brain.get_task_brain",
        lambda: type("B", (), {"sum_cost_for_agent": lambda *a, **k: 15.0})(),
    )
    assert mgr.check_budget("a1") is False


def test_hire_and_fire(employees_home):
    mgr = EmployeeManager(employees_home)
    mgr.load_employees(install_template=False)
    emp = mgr.hire_employee("analyst", role="data", budget_usd_month=7.0)
    assert emp.name == "analyst"
    assert mgr.get_employee("analyst") is not None
    assert mgr.fire_employee("analyst") is True
    assert mgr.get_employee("analyst").enabled is False


def test_delegate_unknown(employees_home):
    mgr = EmployeeManager(employees_home)
    mgr.load_employees(install_template=False)
    out = mgr.delegate_to("missing", "hello")
    assert out["success"] is False


def test_parse_skills_field():
    assert _parse_skills_field(["ghost-publisher", "seo-aeo-geo"]) == [
        "ghost-publisher",
        "seo-aeo-geo",
    ]
    assert _parse_skills_field("a, b") == ["a", "b"]


def test_extract_published_url():
    text = "Done.\nPublished URL: https://blog.example.com/slow-sites-melbourne/"
    assert _extract_published_url(text) == "https://blog.example.com/slow-sites-melbourne/"


def test_load_content_publisher(employees_home):
    _write_yaml(
        employees_home,
        [
            {
                "name": "content-publisher",
                "role": "Ghost CMS",
                "model": "groq/llama-3.3-70b",
                "budget_usd_month": 25.0,
                "enabled": True,
                "skills": ["ghost-publisher", "seo-aeo-geo"],
                "toolsets": ["file", "web", "search", "skills"],
            }
        ],
    )
    mgr = EmployeeManager(employees_home)
    emp = mgr.load_employees(install_template=False)[0]
    assert emp.skills == ["ghost-publisher", "seo-aeo-geo"]
    assert "skills" in mgr._resolve_toolsets(emp)
    assert (employees_home / "agents" / "content-publisher" / "memories").is_dir()
