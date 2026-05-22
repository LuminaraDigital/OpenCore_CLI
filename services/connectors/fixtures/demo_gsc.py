"""Search Console cache fixture."""

DEMO_GSC = {
    "queries": [
        {
            "query": "melbourne digital marketing",
            "impressions": 4200,
            "clicks": 84,
            "ctr": 0.02,
            "position": 8.2,
            "previous_position": 5.1,
        },
        {
            "query": "marketing agency near me",
            "impressions": 5100,
            "clicks": 153,
            "ctr": 0.03,
            "position": 4.8,
            "previous_position": 4.5,
        },
    ],
    "top_pages": [
        {"page": "https://example.com/", "clicks": 420, "impressions": 12000},
        {"page": "https://example.com/services", "clicks": 310, "impressions": 9800},
    ],
    "opportunity_queries": [
        {
            "query": "local seo melbourne",
            "impressions": 1900,
            "ctr": 0.02,
            "position": 6.8,
        },
    ],
    "impressions_total": {"current": 48200, "previous": 52100},
    "site_ctr": {"current": 0.031, "previous": 0.034},
}
