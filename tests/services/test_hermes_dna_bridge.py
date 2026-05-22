"""Tests for Business DNA Hermes/Luminara memory bridge."""

from __future__ import annotations

from pathlib import Path

from services.memory.hermes_dna_bridge import (
    memory_file_path,
    render_business_dna_markdown,
    write_business_dna_memory,
)
from services import business_dna_service as svc
from tests.fixtures.business_dna_luminara import LUMINARA_DIGITAL_DNA, LUMINARA_DIGITAL_PROFILE_ID


def test_render_markdown_sections():
    md = render_business_dna_markdown(LUMINARA_DIGITAL_DNA)
    assert "# Business DNA — Luminara Digital" in md
    assert "## Ideal client profile (ICP)" in md
    assert "## Brand voice" in md
    assert "## Approval rules" in md
    assert "Babatundji" in md or "info@luminara.digital" in md


def test_write_memory_file(tmp_path, monkeypatch):
    home = tmp_path / ".luminara"
    home.mkdir()
    monkeypatch.setenv("LUMINARA_HOME", str(home))

    path = write_business_dna_memory(LUMINARA_DIGITAL_DNA, home=home)
    assert path.is_file()
    assert path.name == f"business_dna_{LUMINARA_DIGITAL_PROFILE_ID}.md"
    assert "agents" in path.parts and "marketing-manager" in path.parts
    content = path.read_text(encoding="utf-8")
    assert "Hyper-specific personalisation" in content


def test_memory_path_matches_service_profile(tmp_path, monkeypatch):
    home = tmp_path / ".luminara"
    home.mkdir()
    monkeypatch.setenv("LUMINARA_HOME", str(home))

    svc.create_profile(LUMINARA_DIGITAL_DNA.model_dump(mode="json"), home=home)
    loaded = svc.load_profile(LUMINARA_DIGITAL_PROFILE_ID, home=home)
    path = memory_file_path(loaded.profile_id, home=home)
    write_business_dna_memory(loaded, home=home)
    assert path.exists()
