"""Sample Business DNA — Luminara Digital (agency self-profile)."""

from __future__ import annotations

from business_dna_schema.schema import BusinessDNA

LUMINARA_DIGITAL_PROFILE_ID = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"

LUMINARA_DIGITAL_DNA = BusinessDNA(
    profile_id=LUMINARA_DIGITAL_PROFILE_ID,
    onboarding_complete=True,
    identity={
        "business_name": "Luminara Digital",
        "trading_name": "Luminara Digital",
        "website": "https://luminaradigital.io",
        "industry": "Digital Marketing & AI",
        "business_type": "Agency",
        "founded_year": 2024,
        "locations_served": ["Melbourne", "Sydney", "Brisbane", "Singapore"],
        "primary_market": "Both",
    },
    services={
        "core_services": [
            "SEO / AEO / GEO",
            "Google Ads management",
            "Meta Ads management",
            "GA4 analytics & reporting",
            "Web strategy & development",
            "AI-powered lead generation",
            "Shopify development",
        ],
        "flagship_offer": "AI-powered growth system — ICP-matched outreach + SEO/Ads under one retainer",
        "price_range": "$1,500–$4,500/month AUD",
        "unique_selling_point": "Hyper-specific personalisation powered by Business DNA — not generic agency templates",
    },
    icp={
        "target_industries": [
            "Allied Health",
            "Legal",
            "HVAC & trades",
            "Hospitality",
            "Professional services",
            "E-commerce",
        ],
        "target_business_size": "5–50 employees",
        "target_revenue": "$500K–$5M AUD annual revenue",
        "target_roles": ["Owner", "Practice Manager", "Marketing Manager", "General Manager"],
        "pain_points": [
            "Cold outreach lands in spam or feels generic",
            "No single view of ICP, voice, and KPIs across channels",
            "Agencies deliver reports but not qualified leads",
            "Google/Meta spend without clear CPL or ROAS targets",
        ],
        "trigger_events": [
            "Opened a new location",
            "Hired first marketing person",
            "Website redesign completed",
            "Competitor outranking on key local terms",
            "Post-funding growth push",
        ],
        "geographic_focus": ["Melbourne", "Greater Victoria", "Sydney", "Singapore", "Southeast Asia metros"],
    },
    brand_voice={
        "tone": "Professional",
        "personality_words": ["trustworthy", "results-driven", "local", "practical", "founder-led"],
        "avoid_words": ["synergy", "disrupt", "game-changer", "world-class", "leverage"],
        "sample_tagline": "AI-powered growth for SMEs who refuse generic marketing",
    },
    goals={
        "primary_goal": "Lead Generation",
        "monthly_lead_target": 40,
        "target_cpl": 85.0,
        "target_roas": 4.0,
        "key_conversion_event": "Book a strategy call",
    },
    approval={
        "auto_approve_reports": True,
        "require_approval_for_emails": True,
        "require_approval_for_ad_changes": True,
        "require_approval_for_content_publish": True,
        "approval_contacts": ["info@luminara.digital", "babatundji@luminara.digital"],
    },
    connected_tools={
        "ga4_property_id": None,
        "google_ads_customer_id": None,
        "search_console_property": "https://luminaradigital.io/",
        "email_platform": "HubSpot",
        "crm": "HubSpot",
    },
    luminara_notes=[
        "Founders: Babatundji and Kim — Melbourne-based.",
        "Position Luminara Agent / Desktop to non-technical agency founders and SMB owners.",
        "Business DNA is the primary moat — always load before outreach or ads work.",
    ],
)
