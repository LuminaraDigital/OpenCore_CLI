"""Desktop Google OAuth loopback redirect URI (must match Google Cloud Console)."""

from __future__ import annotations

import os

# Installed-app clients often register only http://localhost — must match token exchange.
DEFAULT_OAUTH_REDIRECT_URI = "http://localhost"


def get_oauth_redirect_uri() -> str:
    return (
        os.environ.get("GOOGLE_OAUTH_REDIRECT_URI", "").strip()
        or DEFAULT_OAUTH_REDIRECT_URI
    )
