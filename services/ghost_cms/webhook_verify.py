"""Verify Ghost CMS webhook signatures (optional)."""

from __future__ import annotations

import hashlib
import hmac
import os


def ghost_webhook_secret() -> str:
    return os.environ.get("GHOST_WEBHOOK_SECRET", "").strip()


def verify_ghost_signature(body: bytes, signature_header: str, secret: str) -> bool:
    """
    Ghost sends ``X-Ghost-Signature`` as hex HMAC-SHA256 of the raw body.
    If secret is empty, verification is skipped (dev only).
    """
    if not secret:
        return True
    if not signature_header:
        return False
    expected = hmac.new(
        secret.encode("utf-8"),
        body,
        hashlib.sha256,
    ).hexdigest()
    received = signature_header.strip().lower()
    if received.startswith("sha256="):
        received = received[7:]
    return hmac.compare_digest(expected, received)
