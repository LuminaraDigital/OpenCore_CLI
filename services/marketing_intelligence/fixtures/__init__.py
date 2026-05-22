"""Demo fixtures when live connector data is unavailable."""

from services.marketing_intelligence.fixtures.mock_ads import MOCK_ADS_DATA
from services.marketing_intelligence.fixtures.mock_email import MOCK_EMAIL_DATA
from services.marketing_intelligence.fixtures.mock_ga4 import MOCK_GA4_DATA
from services.marketing_intelligence.fixtures.mock_gsc import MOCK_GSC_DATA

__all__ = [
    "MOCK_GA4_DATA",
    "MOCK_ADS_DATA",
    "MOCK_GSC_DATA",
    "MOCK_EMAIL_DATA",
]
