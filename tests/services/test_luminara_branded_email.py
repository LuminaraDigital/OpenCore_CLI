"""Branded email wrapper invariants."""

from services.email.luminara_branded_email import (
    BRAND_NAME,
    prepare_branded_email,
    wrap_html_email,
    wrap_plain_email,
)


def test_plain_footer_includes_brand():
    plain = wrap_plain_email("Hello there")
    assert BRAND_NAME in plain
    assert "luminaradigital.io" in plain


def test_html_includes_brand_and_body():
    html = wrap_html_email("Test message\n\nSecond para")
    assert BRAND_NAME in html
    assert "Test message" in html
    assert "class=\"luminara-cta\"" not in html


def test_html_cta_optional():
    html = wrap_html_email("Hi", cta_label="Book a call", cta_url="https://luminaradigital.io/contact")
    assert "luminara-cta" in html
    assert "Book a call" in html


def test_prepare_returns_multipart_pair():
    plain, html = prepare_branded_email("Outreach body")
    assert "Outreach body" in plain
    assert "Outreach body" in html
    assert plain != html
