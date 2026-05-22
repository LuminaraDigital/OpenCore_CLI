---
name: google-ads-manager
description: "Google Ads PPC structure, RSA templates, and ROAS."
version: 1.0.0
author: Luminara Digital
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [google-ads, ppc, sem, roas, luminara, marketing]
    category: productivity
    related_skills: [meta-ads-manager, luminara-agency, seo-aeo-geo]
---

# Google Ads Manager Skill

Plan, build, audit, and optimise **Google Search** (and related) campaigns for Luminara Digital clients. Use `memory` for account context; delegate deep copy variants to `marketing-manager` employee if configured.

## When to Use

Activate when the user mentions:

- **Google Ads**, **PPC**, **search ads**, **campaign**, **keywords**, **ROAS**
- Quality Score, RSA, search terms, conversion tracking, or budget splits

## Prerequisites

- Access to Google Ads + GA4 (read-only or editor).
- Business goals: leads, e-commerce revenue, or SaaS signups.
- Currency and monthly budget confirmed (default reporting: **AUD** for Luminara clients).

## Campaign Structure

```text
Account
└── Campaign (goal + budget + geo + network)
    └── Ad group (tight theme / intent cluster)
        ├── Keywords (match types)
        └── Ads (RSA + extensions)
```

| Level | Decisions |
|-------|-----------|
| **Campaign** | Objective (Leads / Sales / Traffic), daily budget, locations, languages, networks (Search only unless Display planned) |
| **Ad group** | One intent cluster per group (e.g. "emergency plumber sydney" ≠ "bathroom renovation") |
| **Keywords** | Match type strategy; shared negatives at campaign level |
| **Ads** | RSA + sitelinks, callouts, structured snippets |

**Naming convention:** `[Client]-[Geo]-[Intent]-[Match]` e.g. `Luminara-SYD-Brand-Exact`.

## Keyword Research Workflow

1. **Seed** — brand terms, core services, competitor names (if allowed), site `search_files` / sitemap URLs for themes.
2. **Expand** — Keyword Planner, Search Console queries, competitor SERPs (`web_search`), customer language from CRM.
3. **Filter by intent**

   | Intent | Signals | Bid strategy |
   |--------|---------|--------------|
   | Navigational | brand + "login" | High QS focus, protect brand |
   | Commercial | "best", "pricing", "near me" | Primary growth |
   | Informational | "how to", "what is" | Low bids or negatives unless content funnel |
   | Transactional | "buy", "book", "quote" | Highest priority |

4. **Group** — one primary intent per ad group; 5–20 keywords max per group at launch.

## RSA Ad Copy Framework

**Responsive Search Ads:** up to **15 headlines** (30 chars), **4 descriptions** (90 chars).

**Pinning rules:**

- Pin **only** when legally required or single allowed claim (e.g. regulated industry).
- Prefer unpinned RSAs after 2–4 weeks so Google can learn combinations.
- Pin position 1 for brand name on brand campaigns only.

**Headline mix (aim for variety):**

- 3× brand / offer
- 3× benefit / outcome
- 3× social proof ("Trusted since…", review count if verifiable)
- 3× CTA ("Book Free Quote", "Shop Now")
- 3× keyword insertion `{KeyWord:Default Service}`

**Descriptions:** offer + proof + CTA + risk reversal (guarantee only if true).

## Conversion Tracking Checklist

- [ ] **GA4** property live on all pages; enhanced measurement reviewed
- [ ] **Google Ads ↔ GA4** linked (Admin → Product links)
- [ ] **Primary conversions** imported or created in Google Ads (not vanity metrics only)
- [ ] **Enhanced conversions** enabled where policy allows
- [ ] Thank-you / purchase URLs or events fire in GA4 DebugView
- [ ] **Conversion values** for e-commerce (dynamic) or fixed lead value
- [ ] **Attribution** setting documented (data-driven recommended when eligible)
- [ ] Consent Mode v2 if EU/UK traffic

## Quality Score Improvement

| Factor | Actions |
|--------|---------|
| Expected CTR | Strong RSAs, keyword-ad relevance, extensions |
| Ad relevance | Split ad groups; include keyword in headlines naturally |
| Landing page | Fast LCP, message match, clear CTA, mobile-friendly (see `seo-aeo-geo`) |

Audit: Keywords tab → QS column → filter `< 6` → fix or pause.

## ROAS Framework

```text
ROAS = Conversion value / Ad spend
CPA  = Ad spend / Conversions
```

**Target-setting:**

1. Gross margin % on product/service.
2. Allowable CPA = (AOV × margin) − ops buffer.
3. Target ROAS = 1 / (CPA ÷ AOV) or value-based: `Revenue ÷ Spend`.

| Business type | Starter target ROAS (Search) | Notes |
|---------------|------------------------------|-------|
| E-commerce (Shopify) | 3–5× | Scale when MER holds at 90d |
| Local services | 4–8× lead gen | Use lead value, not revenue |
| SaaS | 2–4× | LTV-based if sales cycle > 30d |
| Professional services | 5–10× | High ticket, low volume |

Document assumptions in every report.

## Budget Allocation Guide

| Bucket | Typical share | Purpose |
|--------|---------------|---------|
| **Brand** | 10–20% | Protect name; cheap conversions |
| **Non-brand core** | 50–70% | Primary growth keywords |
| **Competitor** | 0–15% | Optional; strict CPA cap |
| **Experiment** | 10–15% | New themes, Performance Max tests |

Rebalance monthly from search term + asset reports.

## Negative Keyword List (Starter)

Apply at campaign or shared list — customise per niche:

```text
free, jobs, career, salary, internship, course, tutorial, diy, how to,
wholesale, pdf, login, sign in, cheap, discount code, crack, nulled,
review job, hiring, wikipedia, meaning, definition, vs, comparison only,
near me free, government grant, complaint, lawsuit
```

Add account-specific wastes from **search term reports** weekly.

## Search Term Report Workflow

1. **Date range:** last 14–30 days, min 1 click.
2. Export or review in UI: search terms with spend, conversions, CPA.
3. **Classify:** brand / good / test / negative.
4. **Actions:** add negatives (exact/phrase), promote winners to exact keywords, split new ad groups if theme emerges.
5. Log changes in report appendix.

Use `web_extract` only for public benchmarks — never paste client credentials in chat.

## RSA Templates (Luminara Client Types)

### Local service business

**Headlines (examples):**  
`{KeyWord:Plumber} Sydney` · `Same-Day Service` · `Licensed & Insured` · `Free Quotes` · `5-Star Local Reviews` · `Call Now — Fast Response` · `Fixed Price Options` · `24/7 Emergency` · `Family Owned Since 20XX` · `Servicing [Suburb]`

**Descriptions:**  
`Book a licensed [trade] in [city]. Fast response, upfront pricing. Call or request a quote online today.`  
`Trusted by [X]+ locals. Free quotes. Quality work guaranteed. Limited availability this week.`

### E-commerce (Shopify)

**Headlines:**  
`Shop [Brand] Official` · `Free Shipping Over $X` · `New Season Collection` · `Easy Returns` · `[Product] Sale` · `Australian Owned` · `Buy Now Pay Later` · `Exclusive Online Deals`

**Descriptions:**  
`Discover [category] with fast AU shipping. Secure checkout on our official store.`  
`Limited-time offers on bestsellers. Join thousands of happy customers. Shop now.`

### SaaS / software

**Headlines:**  
`[Product] — Free Trial` · `No Credit Card Required` · `Built for [Persona]` · `Automate [Job]` · `SOC2 / Secure` · `Setup in Minutes` · `Compare Plans` · `Book a Demo`

**Descriptions:**  
`Start your free trial. [Outcome] without spreadsheets. Cancel anytime.`  
`Teams use [Product] to [benefit]. See why [metric] customers switched.`

### Professional services

**Headlines:**  
`[Firm] — [Practice Area]` · `Senior Specialists` · `Confidential Consultation` · `Book a Strategy Call` · `[City] Advisory` · `Trusted Since 20XX`

**Descriptions:**  
`Partner with advisors who understand [industry]. Book a confidential discovery call.`  
`Clear fees. Proven outcomes. Request a tailored proposal today.`

## Sample Reports the Agent Can Generate

### 1. Account Health Snapshot (markdown)

- Spend, conversions, CPA/ROAS vs target (7d / 30d)
- Top 5 campaigns by spend with flag (on/off target)
- QS distribution (# keywords below 6)
- Budget pacing (% of monthly cap used)
- **Actions:** 3 prioritised fixes

### 2. Search Term Waste Report

- Table: term | spend | conv | recommendation (negative / keyword / ad group)
- Estimated monthly savings from negatives

### 3. RSA Asset Performance

- Best/worst headlines & descriptions (when labeled in UI)
- Gaps in headline themes → new copy suggestions

### 4. Month-over-Month Executive Summary

- Narrative for client + KPI table + next-month test plan

## Analysis Frameworks

**ICE prioritisation** for optimisations: Impact × Confidence × Ease (1–10 each).

**Weekly rhythm:**

| Day | Task |
|-----|------|
| Mon | Budget pacing, weekend performance |
| Wed | Search terms + negatives |
| Fri | RSA tests, extension updates |

## Recommended KPI Targets

| KPI | Healthy range (Search) |
|-----|------------------------|
| CTR | 3–8% (brand higher) |
| Conversion rate (site) | 2–8% lead gen; 1–3% e-comm cold |
| CPA vs target | ≤ target + 15% |
| ROAS | Per framework above |
| Impression share (brand) | > 90% |
| IS lost (budget) | < 15% on core campaigns |

## Procedure

1. Clarify goal, geo, budget, and offer.
2. Map structure (campaigns / ad groups).
3. Run keyword workflow; load negatives.
4. Draft RSAs from templates; customise claims.
5. Verify tracking checklist.
6. Deliver chosen report type + 30-day test roadmap.

## Pitfalls

- Do not guarantee positions or ROAS.
- No trademark bidding on competitors without legal clearance.
- Avoid single-keyword ad groups at scale without automation discipline.
- Performance Max ≠ replacement for brand Search protection.

## Verification

- [ ] Structure diagram matches client goals
- [ ] Tracking checklist complete or gaps listed
- [ ] RSAs meet character limits
- [ ] Negatives applied for obvious waste
- [ ] Report includes KPIs vs targets and next actions
