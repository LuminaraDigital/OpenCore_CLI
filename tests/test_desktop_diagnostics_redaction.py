"""Mirrors apps/desktop/src/main/diagnostics.ts redaction — no secrets in exports."""

from __future__ import annotations

import re

# Keep in sync with SECRET_PATTERNS in diagnostics.ts
_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"api[_-]?key[\"']?\s*[:=]\s*\S+", re.I), "api_key=[REDACTED]"),
    (re.compile(r"Bearer\s+[A-Za-z0-9._-]+", re.I), "Bearer [REDACTED]"),
    (re.compile(r"sk-[A-Za-z0-9]{8,}"), "[REDACTED]"),
    (re.compile(r"ya29\.[A-Za-z0-9._-]+"), "[REDACTED]"),
    (re.compile(r"AIza[0-9A-Za-z_-]{20,}"), "[REDACTED]"),
    (
        re.compile(
            r"-----BEGIN[A-Z ]+PRIVATE KEY-----[\s\S]*?-----END[A-Z ]+PRIVATE KEY-----"
        ),
        "[REDACTED_PRIVATE_KEY]",
    ),
]


def redact_sensitive_data(text: str) -> str:
    out = text
    for pattern, repl in _PATTERNS:
        out = pattern.sub(repl, out)
    return out


def test_redact_api_keys_and_tokens():
    raw = (
        'api_key=sk-live-secret12345\n'
        "GHOST_ADMIN_API_KEY=abc:deadbeef\n"
        "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.xxx\n"
        "google: ya29.a0AfH6SMBx-example\n"
        "maps: AIzaSyD-example-key-material\n"
    )
    redacted = redact_sensitive_data(raw)
    assert "sk-live" not in redacted
    assert "deadbeef" not in redacted
    assert "eyJhbGci" not in redacted
    assert "ya29." not in redacted
    assert "AIzaSyD" not in redacted
    assert "REDACTED" in redacted


def test_redact_private_key_block():
    pem = "-----BEGIN RSA PRIVATE KEY-----\nMIIE\n-----END RSA PRIVATE KEY-----"
    assert "BEGIN RSA" not in redact_sensitive_data(pem)
