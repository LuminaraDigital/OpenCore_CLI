"""Realistic GA4-style fixture for demo / offline mode."""

MOCK_GA4_DATA = {
    "sessions": {"current": 4280, "previous": 5480, "wow_change": -21.9},
    "users": {"current": 3610, "previous": 4520, "wow_change": -20.1},
    "conversions": {"current": 94, "previous": 78, "wow_change": 20.5},
    "conversion_rate": {"current": 0.022, "previous": 0.0142, "wow_change": 54.9},
    "source_medium": [
        {"source_medium": "google / organic", "sessions": 1820, "previous": 2340, "wow_change": -22.2},
        {"source_medium": "google / cpc", "sessions": 1240, "previous": 1580, "wow_change": -21.5},
        {"source_medium": "direct / (none)", "sessions": 680, "previous": 720, "wow_change": -5.6},
        {"source_medium": "facebook / paid", "sessions": 340, "previous": 520, "wow_change": -34.6},
    ],
    "top_landing_pages": [
        {
            "path": "/services",
            "sessions": 980,
            "conversions": 28,
            "previous_position_note": "Lost ~3 positions for 'Melbourne digital marketing'",
        },
        {"path": "/", "sessions": 1120, "conversions": 41},
        {"path": "/contact", "sessions": 420, "conversions": 19},
        {"path": "/blog/seo-tips", "sessions": 210, "conversions": 3},
    ],
    "algorithm_note": "Google broad core update rolled out 2026-05-12",
}
