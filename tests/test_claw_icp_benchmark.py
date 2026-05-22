"""Benchmark: sequential ICPResearcher vs ParallelICPResearcher (mock claw)."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from services.lead_gen.fixtures.mock_candidates import MOCK_CANDIDATES
from services.lead_gen.parallel_icp_researcher import ParallelICPResearcher
from services.runtimes.claw_runtime import ClawRuntime


@pytest.fixture
def mock_businesses():
    return [
        c.get("website") or c["business_name"] for c in MOCK_CANDIDATES[:10]
    ]


@pytest.fixture
def profile_env(tmp_path, monkeypatch):
    home = tmp_path / ".luminara"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setenv("LUMINARA_HOME", str(home))

    from business_dna_schema.schema import BusinessDNA

    profile = BusinessDNA.model_validate(
        {
            "profile_id": "claw-bench-profile",
            "identity": {
                "business_name": "Luminara Digital",
                "website": "https://luminaradigital.io",
                "industry": "Digital Marketing",
            },
            "icp": {
                "target_industries": ["Allied Health", "Legal", "HVAC & trades"],
                "geographic_focus": ["Melbourne VIC", "Sydney NSW"],
                "pain_points": ["low Google visibility"],
                "trigger_events": ["Review surge"],
            },
        }
    )
    from services import business_dna_service as dna_svc

    dna_svc.create_profile(profile.model_dump())
    return profile.profile_id


def test_parallel_icp_research_batch_mock_claw(profile_env, mock_businesses):
    rt = ClawRuntime()
    assert rt.detect() is False  # no binary in CI

    researcher = ParallelICPResearcher(runtime=rt)
    leads = researcher.research_batch(
        profile_env, mock_businesses, batch_size=5
    )
    assert len(leads) >= 1
    assert all(1 <= l.fit_score <= 10 for l in leads)


def test_benchmark_reports_speedup(profile_env, mock_businesses):
    with patch("services.lead_gen.icp_researcher.LuminaraBrainClient") as brain_cls:
        brain = brain_cls.return_value

        def complete_json(prompt, **kwargs):
            return {
                "fit_score": 8,
                "reasoning": "Mock brain",
                "factors": {"industry_match": True},
            }

        brain.complete_json.side_effect = complete_json

        report = ParallelICPResearcher.benchmark_sequential_vs_parallel(
            profile_env,
            mock_businesses,
        )

    assert report["business_count"] == len(mock_businesses[:10])
    assert "sequential_seconds" in report
    assert "parallel_seconds" in report
    assert report["parallel_seconds"] >= 0
    # With mock claw, parallel should complete (may or may not beat seq on tiny N)
    print("\n--- Claw ICP benchmark ---")
    print(f"  Sequential: {report['sequential_seconds']}s")
    print(f"  Parallel:   {report['parallel_seconds']}s")
    print(f"  Speedup:    {report['speedup_ratio']}x")
    print(f"  Per biz:    {report['target_seconds_per_business_parallel']}s")


def test_claw_runtime_mock_prompt():
    rt = ClawRuntime()
    out = rt.run_prompt("ICP research for https://example.com")
    assert "fit_score" in out or "business_name" in out


def test_claw_skill_port(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / ".luminara"))
    from services.runtimes.claw_skill_adapter import port_skill_to_claw

    skill = tmp_path / "icp-research" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text(
        "---\nname: icp-research\ndescription: Test skill.\n---\n\n# Body\n",
        encoding="utf-8",
    )
    out = port_skill_to_claw(skill, claw_name="luminara-icp-research")
    assert out.is_file()
    text = out.read_text(encoding="utf-8")
    assert "luminara-icp-research" in text
