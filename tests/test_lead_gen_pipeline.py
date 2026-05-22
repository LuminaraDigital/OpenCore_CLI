"""
Full lead-gen pipeline test (mock brain — no Ollama required).

Prints outputs and prompts used at each step.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from business_dna_schema.schema import BusinessDNA
from services import business_dna_service as dna_svc
from services.lead_gen import prompts
from services.lead_gen.conversation_scorer import ConversationScorer
from services.lead_gen.email_personaliser import ColdEmailPersonaliser
from services.lead_gen.follow_up_sequencer import FollowUpSequencer
from services.lead_gen.icp_researcher import ICPResearcher
from services.lead_gen.models import LeadCandidate, Message


def _mock_brain_responses():
    """Return JSON payloads the brain would produce."""

    def complete_json(prompt: str, **kwargs):
        if "Score this business" in prompt:
            return {
                "fit_score": 8,
                "reasoning": "Strong ICP match with active trigger.",
                "factors": {
                    "industry_match": True,
                    "location_match": True,
                    "size_match": True,
                    "trigger_detected": True,
                    "hiring_marketing": False,
                    "is_existing_client": False,
                    "recent_redesign": False,
                },
            }
        if "cold outreach email" in prompt.lower() or "subject_variants" in prompt:
            return {
                "subject_variants": [
                    "Harbour Dental — quick idea",
                    "Noticed your 4.8 Google rating",
                    "Melbourne dental — 15 min?",
                ],
                "opening_line": (
                    "I noticed your Google review score jumped to 4.8 "
                    "with 214 reviews — that's serious trust in Melbourne."
                ),
                "problem_connection": (
                    "Most practices with that social proof still lose bookings "
                    "because the site doesn't make the next step obvious."
                ),
                "value_proposition": (
                    "We help owners turn that trust into booked consults without generic outreach."
                ),
                "social_proof": "We work with allied health teams across Victoria.",
                "cta": "Worth a 15-minute call this week?",
                "ps_line": "P.S. Happy to share one quick win even if we don't work together.",
                "body_markdown": "Full body assembled by test mock.",
                "hook_observation": "4.8 stars, 214 reviews, weak site CTA",
            }
        if "Score this sales conversation" in prompt:
            return {
                "probability_score": 82,
                "trajectory": "hot",
                "positive_signals": ["Asked about pricing", "Mentioned timeline"],
                "negative_signals": [],
                "recommended_next_action": "Send calendar link within 24 hours",
                "urgency": "hot",
                "suggested_response_draft": "Great — does Tuesday 10am work for a quick call?",
            }
        if "Draft follow-up email" in prompt:
            return {
                "subject": "Thought you'd find this useful",
                "body": "Following up with a short value-add note.",
                "angle": "value_add",
            }
        return {}

    return complete_json


@pytest.fixture
def mock_brain():
    brain = MagicMock()
    brain.complete_json.side_effect = _mock_brain_responses()
    return brain


@pytest.fixture
def profile_env(tmp_path, monkeypatch):
    home = tmp_path / ".luminara"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    profile = BusinessDNA.model_validate(
        {
            "profile_id": "lead-pipeline-test",
            "identity": {
                "business_name": "Luminara Digital",
                "website": "https://luminaradigital.io",
                "industry": "Digital Marketing",
            },
            "icp": {
                "target_industries": ["Allied Health", "Legal", "HVAC & trades"],
                "geographic_focus": ["Melbourne"],
                "pain_points": ["Generic cold outreach"],
                "trigger_events": ["Review surge"],
            },
        }
    )
    dna_svc.create_profile(profile.model_dump())
    return profile


@patch("services.lead_gen.research_web.httpx.get")
def test_full_lead_gen_pipeline(mock_get, mock_brain, profile_env, capsys):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.text = (
        "<html><head><title>Harbour Dental Melbourne</title>"
        '<meta name="description" content="Family dental care" />'
        "</head><body><h1>Welcome</h1><a href='/book'>Book now</a></body></html>"
    )
    mock_resp.raise_for_status = MagicMock()
    mock_get.return_value = mock_resp

    profile_id = profile_env.profile_id
    researcher = ICPResearcher(brain=mock_brain)
    candidates = researcher.research_matching_businesses(profile_id, batch_size=3)
    assert candidates
    lead = candidates[0]

    personaliser = ColdEmailPersonaliser(brain=mock_brain)
    draft = personaliser.draft_outreach(lead, profile_env)
    assert draft.subject_variants
    assert draft.prompt_used
    assert "OBLITERATUS" in draft.prompt_used or "copywriter" in draft.prompt_used.lower()

    thread = [
        Message(role="rep", content="Sent initial outreach."),
        Message(role="lead", content="What's your pricing for a 3-location practice?"),
    ]
    score = ConversationScorer(brain=mock_brain).score_conversation(thread, lead)
    assert score.probability_score >= 60
    assert score.prompt_used

    sequence = FollowUpSequencer(brain=mock_brain).generate_sequence(
        lead, draft, profile_env, sequence_length=5
    )
    assert len(sequence) >= 1

    out = {
        "prompts_documented": {
            "icp_scoring": prompts.ICP_FIT_SCORING_PROMPT[:120] + "...",
            "cold_email": prompts.COLD_EMAIL_PROMPT[:120] + "...",
            "conversation": prompts.CONVERSATION_SCORING_PROMPT[:120] + "...",
            "follow_up": prompts.FOLLOW_UP_PROMPT[:120] + "...",
            "obliteratus_fragment": prompts.OBLITERATUS_COPYWRITER_FRAGMENT,
        },
        "lead": {
            "business_name": lead.business_name,
            "fit_score": lead.fit_score,
            "fit_reasoning": lead.fit_reasoning,
        },
        "email_subjects": draft.subject_variants,
        "email_hook": draft.hook_observation,
        "conversation_score": score.probability_score,
        "trajectory": score.trajectory,
        "follow_ups": len(sequence),
    }
    print("\n=== LEAD GEN PIPELINE OUTPUT ===\n")
    print(json.dumps(out, indent=2))

    cap = capsys.readouterr()
    assert "LEAD GEN PIPELINE OUTPUT" in cap.out

