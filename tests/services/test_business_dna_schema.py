"""Tests for Business DNA schema validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from business_dna_schema.schema import BusinessDNA
from tests.fixtures.business_dna_luminara import LUMINARA_DIGITAL_DNA


def test_luminara_fixture_valid():
    profile = LUMINARA_DIGITAL_DNA
    assert profile.identity.business_name == "Luminara Digital"
    assert profile.goals.target_cpl == 85.0
    assert profile.onboarding_complete is True
    assert len(profile.icp.pain_points) >= 3


def test_from_flat_dict():
    flat = {
        "business_name": "Acme Plumbing",
        "website": "https://acme.example",
        "industry": "HVAC",
        "core_services": ["SEO", "Google Ads"],
        "flagship_offer": "Local lead gen",
        "target_industries": ["HVAC"],
        "tone": "Conversational",
        "primary_goal": "Lead Generation",
        "key_conversion_event": "Phone call",
    }
    profile = BusinessDNA.from_flat_dict(flat)
    assert profile.identity.business_name == "Acme Plumbing"
    assert profile.services.core_services == ["SEO", "Google Ads"]
    assert profile.brand_voice.tone == "Conversational"


def test_requires_business_name_and_website():
    with pytest.raises(ValidationError):
        BusinessDNA.from_flat_dict({"website": "https://x.example"})


def test_invalid_business_type():
    with pytest.raises(ValidationError):
        BusinessDNA.from_flat_dict(
            {
                "business_name": "X",
                "website": "https://x.example",
                "industry": "Test",
                "business_type": "Startup",
            }
        )


def test_roundtrip_model_dump():
    data = LUMINARA_DIGITAL_DNA.model_dump(mode="json")
    restored = BusinessDNA.model_validate(data)
    assert restored.profile_id == LUMINARA_DIGITAL_DNA.profile_id
    assert restored.identity.website == "https://luminaradigital.io"
