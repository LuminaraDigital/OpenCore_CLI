"""Gmail app password bridge (no live IMAP)."""

from __future__ import annotations

import os

import pytest

from services.lead_gen.gmail_imap import (
    apply_gmail_app_password_env,
    gmail_app_password_configured,
    normalize_app_password,
)


def test_normalize_app_password_strips_spaces():
    assert normalize_app_password("abcd efgh ijkl mnop") == "abcdefghijklmnop"


def test_gmail_configured_from_env(monkeypatch):
    monkeypatch.setenv("LUMINARA_GMAIL_ADDRESS", "user@example.com")
    monkeypatch.setenv("LUMINARA_GMAIL_APP_PASSWORD", "abcd efgh ijkl mnop")
    assert gmail_app_password_configured()
    n = apply_gmail_app_password_env()
    assert n >= 5
    assert os.environ.get("SMTP_HOST") == "smtp.gmail.com"
    assert os.environ.get("SMTP_PASSWORD") == "abcdefghijklmnop"
