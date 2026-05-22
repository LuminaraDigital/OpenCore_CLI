"""GA4-shaped cache fixture (30-day summary + WoW)."""

from __future__ import annotations

DEMO_GA4 = {
    "sessions": {"current": 4280, "previous": 5480, "wow_change": -21.9},
    "users": {"current": 3610, "previous": 4520, "wow_change": -20.1},
    "new_users": {"current": 2890, "previous": 3710, "wow_change": -22.1},
    "conversions": {"current": 94, "previous": 78, "wow_change": 20.5},
    "conversion_rate": {"current": 0.022, "previous": 0.0142, "wow_change": 54.9},
    "daily": [
        {"date": "2026-05-01", "sessions": 620, "users": 510, "conversions": 12},
        {"date": "2026-05-08", "sessions": 580, "users": 490, "conversions": 11},
    ],
    "conversions_by_event": [
        {"event": "generate_lead", "count": 62},
        {"event": "book_call", "count": 32},
    ],
    "source_medium": [
        {"source_medium": "google / organic", "sessions": 1820, "previous": 2340, "wow_change": -22.2},
        {"source_medium": "google / cpc", "sessions": 1240, "previous": 1580, "wow_change": -21.5},
        {"source_medium": "direct / (none)", "sessions": 680, "previous": 720, "wow_change": -5.6},
    ],
    "top_landing_pages": [
        {"path": "/services", "sessions": 980, "conversions": 28},
        {"path": "/", "sessions": 1120, "conversions": 41},
        {"path": "/contact", "sessions": 420, "conversions": 19},
    ],
    "algorithm_note": "Google broad core update rolled out 2026-05-12",
}
