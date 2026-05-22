"""Email platform cache fixture (Mailchimp-shaped)."""

DEMO_EMAIL = {
    "platform": "Mailchimp",
    "open_rate": {"current": 0.34, "previous": 0.29, "wow_change": 17.2},
    "click_rate": {"current": 0.042, "previous": 0.038, "wow_change": 10.5},
    "list_health": {
        "total_subscribers": 8420,
        "growth_rate_pct": 2.4,
        "unsubscribe_rate_pct": 0.18,
    },
    "campaigns": [
        {"name": "May newsletter", "sent": 8100, "opens": 2511, "clicks": 316, "unsubscribes": 12},
        {"name": "Case study blast", "sent": 4200, "opens": 1722, "clicks": 231, "unsubscribes": 4},
    ],
    "top_subject_lines": [
        "3 fixes that recovered $4k in ad waste",
        "Your May marketing scorecard",
    ],
}
