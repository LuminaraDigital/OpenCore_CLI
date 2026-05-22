"""Honest-data policy — no demo fixtures unless explicitly enabled."""

from __future__ import annotations

import os


def use_demo_fixtures() -> bool:
    """When false (default), connectors and intelligence never invent sample metrics."""
    return os.environ.get("LUMINARA_USE_FIXTURES", "0").lower() in (
        "1",
        "true",
        "yes",
        "on",
    )
