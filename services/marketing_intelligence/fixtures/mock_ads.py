"""Google Ads performance fixture."""

MOCK_ADS_DATA = {
    "spend_aud": {"current": 2840, "previous": 3120},
    "conversions": {"current": 38, "previous": 34},
    "campaigns": [
        {"name": "Brand - Search", "spend": 420, "conversions": 18, "quality_score_avg": 8.2},
        {"name": "Services - Non-brand", "spend": 1580, "conversions": 12, "quality_score_avg": 5.1},
        {"name": "Remarketing", "spend": 840, "conversions": 8, "quality_score_avg": 6.4},
    ],
    "keywords": [
        {"keyword": "plumber melbourne", "spend": 186, "conversions": 0, "days": 30},
        {"keyword": "digital marketing agency", "spend": 142, "conversions": 4, "days": 30},
        {"keyword": "google ads management", "spend": 98, "conversions": 0, "days": 30},
        {"keyword": "seo services sydney", "spend": 76, "conversions": 2, "days": 30},
        {"keyword": "cheap marketing", "spend": 64, "conversions": 0, "days": 30},
    ],
    "ad_groups": [
        {"name": "Generic services", "quality_score": 4, "spend": 890},
        {"name": "Brand terms", "quality_score": 9, "spend": 410},
    ],
    "ad_copy_last_updated_days": 94,
}
