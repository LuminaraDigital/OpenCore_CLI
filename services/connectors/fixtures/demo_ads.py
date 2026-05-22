"""Google Ads cache fixture."""

DEMO_GOOGLE_ADS = {
    "spend_aud": {"current": 2840, "previous": 3120},
    "conversions": {"current": 38, "previous": 34},
    "campaigns": [
        {"name": "Brand - Search", "impressions": 42000, "clicks": 2100, "conversions": 18, "cost": 420, "roas": 4.2},
        {"name": "Services - Non-brand", "impressions": 88000, "clicks": 3200, "conversions": 12, "cost": 1580, "roas": 2.1},
    ],
    "ad_groups": [
        {"name": "Generic services", "impressions": 44000, "clicks": 1800, "conversions": 6, "cost": 890, "quality_score": 4},
    ],
    "keywords": [
        {"keyword": "plumber melbourne", "spend": 186, "conversions": 0, "quality_score": 3, "avg_position": 2.1},
        {"keyword": "digital marketing agency", "spend": 142, "conversions": 4, "quality_score": 7, "avg_position": 3.4},
        {"keyword": "google ads management", "spend": 98, "conversions": 0, "quality_score": 5, "avg_position": 4.2},
    ],
    "search_terms": [
        {"term": "marketing agency melbourne", "spend": 210, "clicks": 88, "conversions": 3},
        {"term": "seo services", "spend": 165, "clicks": 72, "conversions": 1},
    ],
    "wasted_keywords": [
        {"keyword": "plumber melbourne", "spend": 186, "conversions": 0, "days": 30},
        {"keyword": "google ads management", "spend": 98, "conversions": 0, "days": 30},
    ],
}
