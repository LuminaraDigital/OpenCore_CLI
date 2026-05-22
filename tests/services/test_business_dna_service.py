"""Tests for Business DNA CRUD service."""

from __future__ import annotations

from pathlib import Path

import pytest

from services import business_dna_service as svc
from tests.fixtures.business_dna_luminara import LUMINARA_DIGITAL_DNA, LUMINARA_DIGITAL_PROFILE_ID


@pytest.fixture
def dna_home(tmp_path, monkeypatch):
    home = tmp_path / ".luminara"
    home.mkdir()
    monkeypatch.setenv("LUMINARA_HOME", str(home))
    monkeypatch.setenv("HERMES_HOME", str(home))
    return home


def test_create_load_update_list(dna_home: Path):
    created = svc.create_profile(LUMINARA_DIGITAL_DNA.model_dump(mode="json"), home=dna_home)
    assert created.profile_id == LUMINARA_DIGITAL_PROFILE_ID

    loaded = svc.load_profile(created.profile_id, home=dna_home)
    assert loaded.identity.business_name == "Luminara Digital"

    updated = svc.update_profile(
        created.profile_id,
        {"monthly_lead_target": 50, "luminara_notes": ["Q2 pipeline focus: allied health"]},
        home=dna_home,
    )
    assert updated.goals.monthly_lead_target == 50
    assert "Q2 pipeline focus" in updated.luminara_notes[0]

    profiles = svc.list_profiles(home=dna_home)
    assert len(profiles) == 1
    assert profiles[0].profile_id == created.profile_id


def test_load_missing_raises(dna_home: Path):
    with pytest.raises(FileNotFoundError):
        svc.load_profile("missing-id", home=dna_home)


def test_export_profile_for_agent(dna_home: Path):
    svc.create_profile(LUMINARA_DIGITAL_DNA.model_dump(mode="json"), home=dna_home)
    block = svc.export_profile_for_agent(LUMINARA_DIGITAL_PROFILE_ID, home=dna_home)
    assert "Luminara Digital" in block
    assert "Business DNA" in block
    assert "Ideal client" in block
    assert "Approval rules" in block


def test_generate_icp_summary_three_paragraphs(dna_home: Path):
    svc.create_profile(LUMINARA_DIGITAL_DNA.model_dump(mode="json"), home=dna_home)
    summary = svc.generate_icp_summary(LUMINARA_DIGITAL_PROFILE_ID, home=dna_home)
    paragraphs = [p for p in summary.split("\n\n") if p.strip()]
    assert len(paragraphs) == 3
    assert "Luminara Digital" in paragraphs[0]
    assert "Qualify" in paragraphs[2]
