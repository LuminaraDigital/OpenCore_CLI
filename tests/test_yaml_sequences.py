"""YAML sequence loader."""

from __future__ import annotations

from pathlib import Path

import pytest

from services.lead_gen.yaml_sequences import (
    discover_yaml_sequences,
    list_yaml_templates,
    yaml_to_industry_template,
)


def test_repo_example_sequence_loads():
    rows = list_yaml_templates()
    ids = {r["id"] for r in rows}
    assert "example-trades" in ids


def test_yaml_to_template_structure():
    found = discover_yaml_sequences()
    assert "example-trades" in found
    tmpl = yaml_to_industry_template(found["example-trades"])
    assert tmpl.initial_subject_templates
    assert len(tmpl.follow_ups) >= 2


def test_resolve_yaml_in_sequence_engine():
    from services.lead_gen.sequence_engine import build_template_sequence_payload

    payload = build_template_sequence_payload(
        "example-trades",
        business_name="Acme HVAC",
        industry="trades",
        location="Melbourne",
        meta={},
    )
    assert payload["sequence"]
    assert payload["initial_subjects"]
