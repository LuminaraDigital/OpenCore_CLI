"""Email platform fixture."""

MOCK_EMAIL_DATA = {
    "open_rate": {"current": 0.34, "previous": 0.29, "wow_change": 17.2},
    "click_rate": {"current": 0.042, "previous": 0.038, "wow_change": 10.5},
    "campaigns": [
        {"name": "May newsletter", "open_rate": 0.31, "click_rate": 0.039},
        {"name": "Case study blast", "open_rate": 0.41, "click_rate": 0.055},
        {"name": "Re-engagement", "open_rate": 0.22, "click_rate": 0.018},
    ],
    "top_subject_lines": [
        "3 fixes that recovered $4k in ad waste",
        "Your May marketing scorecard",
    ],
}
