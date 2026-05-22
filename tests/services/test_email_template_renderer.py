"""Outreach HTML template renderer."""

from services.email.template_renderer import (
    list_templates,
    render_outreach_3d,
    render_outreach_pro,
    render_outreach_promo,
    render_outreach_template,
)


def test_list_templates_has_flagship():
    ids = {t["id"] for t in list_templates()}
    assert "outreach_3d" in ids
    assert "outreach_pro" in ids
    assert "outreach_promo" in ids
    assert "outreach_minimal" in ids


def test_outreach_3d_has_interactive_classes():
    html = render_outreach_3d(
        {
            "business_name": "Harbour Dental",
            "hook_observation": "Strong reviews; site CTA is buried.",
            "opening_line": "Hi team,",
            "value_proposition": "We help clinics convert trust into bookings.",
            "cta": "Book 15 minutes",
        }
    )
    assert "lm-product" in html
    assert "lm-stat" in html
    assert "Harbour Dental" in html
    assert "lm-ghost-cta" in html
    assert ":hover" in html


def test_outreach_promo_has_offer_band():
    html = render_outreach_promo(
        {"promo_headline": "2 strategy slots left", "body_markdown": "Quick note."}
    )
    assert "lm-promo-band" in html
    assert "2 strategy slots" in html


def test_outreach_pro_renders_brand_and_hook():
    html = render_outreach_pro(
        {
            "business_name": "Harbour Dental",
            "hook_observation": "Your 4.8★ reviews are strong but the site CTA is buried.",
            "opening_line": "Hi team —",
            "problem_connection": "Most practices lose bookings after the click.",
            "value_proposition": "We help turn trust into consults.",
            "social_proof": "Similar clinics saw 30% more form fills.",
            "cta": "Book 15 minutes",
            "cta_url": "https://luminaradigital.io/contact",
        }
    )
    assert "Luminara Digital" in html
    assert "4.8" in html or "reviews" in html.lower()
    assert "lm-cta" in html
    assert "lm-tile" in html
    assert ":hover" in html


def test_render_dispatcher():
    html = render_outreach_template(
        {"body_markdown": "Hello\n\nWorld", "cta": "Reply"},
        template_id="outreach_minimal",
    )
    assert "Hello" in html
    assert "Luminara" in html
