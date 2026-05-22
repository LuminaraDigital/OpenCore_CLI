"""Search Console fixture."""

MOCK_GSC_DATA = {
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
            "query": "google ads agency melbourne",
            "impressions": 2800,
            "clicks": 112,
            "ctr": 0.04,
            "position": 6.4,
            "previous_position": 6.8,
        },
        {
            "query": "local seo melbourne",
            "impressions": 1900,
            "clicks": 38,
            "ctr": 0.02,
            "position": 9.1,
            "previous_position": 7.2,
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
    "site_ctr": {"current": 0.031, "previous": 0.034},
    "impressions_total": {"current": 48200, "previous": 52100},
}
