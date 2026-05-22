"""Marketing skills — frontmatter, structure, employee handoffs."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from agent.skill_commands import scan_skill_commands
from agent.skill_utils import parse_frontmatter

REPO_ROOT = Path(__file__).resolve().parents[2]
MARKETING_SKILLS = REPO_ROOT / "skills" / "marketing"

SKILL_DIRS = (
    "icp-research",
    "cold-email-personaliser",
    "weekly-intel-report",
    "lead-scorer",
)

REQUIRED_SECTIONS = (
    "## When to Use",
    "## Prerequisites",
    "## How to Run",
    "## Quick Reference",
    "## Procedure",
    "## Pitfalls",
    "## Verification",
)


@pytest.fixture(params=SKILL_DIRS)
def skill_md_path(request) -> Path:
    path = MARKETING_SKILLS / request.param / "SKILL.md"
    assert path.is_file(), f"missing {path}"
    return path


@pytest.fixture
def skill_content(skill_md_path: Path) -> str:
    return skill_md_path.read_text(encoding="utf-8")


@pytest.fixture
def frontmatter(skill_content: str) -> dict:
    fm, _ = parse_frontmatter(skill_content)
    return fm


def test_all_marketing_skill_dirs_exist():
    for name in SKILL_DIRS:
        assert (MARKETING_SKILLS / name / "SKILL.md").is_file()


def test_description_under_60_chars(frontmatter):
    desc = str(frontmatter.get("description", ""))
    assert desc.endswith("."), desc
    assert len(desc) <= 60, f"description {len(desc)} chars: {desc!r}"


def test_name_matches_directory(skill_md_path, frontmatter):
    assert frontmatter["name"] == skill_md_path.parent.name


def test_required_sections_present(skill_content):
    for heading in REQUIRED_SECTIONS:
        assert heading in skill_content, f"missing {heading}"


def test_uses_hermes_tools_not_shell(skill_content):
    lowered = skill_content.lower()
    assert "web_search" in skill_content or "read_file" in skill_content
    assert "grep " not in lowered and "curl " not in lowered


@pytest.mark.parametrize(
    "skill_dir,employee_ref",
    [
        ("icp-research", "lead-gen-specialist"),
        ("cold-email-personaliser", "lead-gen-specialist"),
        ("weekly-intel-report", "analytics-analyst"),
        ("lead-scorer", "sales-coach"),
    ],
)
def test_employee_handoff_documented(skill_dir, employee_ref):
    text = (MARKETING_SKILLS / skill_dir / "SKILL.md").read_text(encoding="utf-8")
    assert employee_ref in text


def test_icp_research_business_dna_reference():
    text = (MARKETING_SKILLS / "icp-research" / "SKILL.md").read_text(encoding="utf-8")
    assert "Business DNA" in text
    assert "20" in text


def test_weekly_intel_anomaly_threshold():
    text = (MARKETING_SKILLS / "weekly-intel-report" / "SKILL.md").read_text(encoding="utf-8")
    assert "15%" in text
    assert "auto_approve_reports" in text


def test_lead_scorer_output_bands():
    text = (MARKETING_SKILLS / "lead-scorer" / "SKILL.md").read_text(encoding="utf-8")
    assert "hot" in text.lower() and "warm" in text.lower() and "cold" in text.lower()
    assert "1–100" in text or "1-100" in text


def test_marketing_skills_discovered_in_scan(monkeypatch, tmp_path):
    """Marketing skills register as slash commands when installed under HERMES_HOME/skills."""
    import shutil

    home = tmp_path / ".luminara"
    skills_home = home / "skills"
    skills_home.mkdir(parents=True)
    for name in SKILL_DIRS:
        shutil.copytree(MARKETING_SKILLS / name, skills_home / name)

    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setattr("tools.skills_tool.SKILLS_DIR", skills_home)

    cmds = scan_skill_commands()
    slugs = {meta.get("name") for meta in cmds.values()}
    for name in SKILL_DIRS:
        assert name in slugs, f"/{name} not in scan: {sorted(slugs)[:20]}"
