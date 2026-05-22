---
name: meta-ads-manager
description: "Meta Ads campaigns, audiences, pixel, and templates."
version: 1.0.0
author: Luminara Digital
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [meta-ads, facebook, instagram, paid-social, luminara, marketing]
    category: productivity
    related_skills: [google-ads-manager, luminara-agency, seo-aeo-geo]
---

# Meta Ads Manager Skill

Plan, launch, audit, and scale **Facebook & Instagram** campaigns for Luminara Digital clients. Covers objectives, audiences, creative, **Pixel**, **Conversions API (CAPI)**, budgeting, and scaling.

## When to Use

Activate when the user mentions:

- **Facebook Ads**, **Instagram Ads**, **Meta Ads**, **social ads**
- Pixel, CAPI, lookalikes, Advantage+, creative testing, ad set budget

## Prerequisites

- Meta Business Manager + ad account access.
- Facebook Page and Instagram account connected.
- Landing pages HTTPS; privacy policy URL for lead forms.
- Default reporting currency: **AUD** unless client specifies otherwise.

## Campaign Objective Selection

| Funnel stage | Meta objective | Use when |
|--------------|----------------|----------|
| **Awareness** | Awareness, Reach, Video views | New brand, creative tests, top funnel |
| **Traffic** | Traffic, Engagement | Content, blog, warm-up (watch CPA to site) |
| **Leads** | Leads, Instant Forms, Messages | B2B services, high-intent forms |
| **Sales** | Sales (Conversions), Catalog | E-commerce, DPA, proven pixel events |

**Rule:** optimise to the **deepest reliable event** (Purchase > Lead > AddToCart > ViewContent). Do not optimise Traffic if Sales events are stable.

## Audience Targeting Framework

### Cold (prospecting)

- **Interest stacks:** 2–4 related interests per ad set (not OR-heavy mega stacks).
- **Broad:** minimal interests + strong creative (post-iOS 14.5+ common).
- **Lookalikes:** 1–3% Purchasers or Leads (seed ≥ 100 events ideal).

### Warm (consideration)

- Website visitors 30–180d (exclude purchasers).
- Video viewers 50%+ 30d.
- Page/IG engagers 90d.
- Lead form openers non-submitters.

### Hot (retargeting)

- Purchasers 30–180d (exclude for prospecting).
- High-value purchasers (top 25% LTV if data available).
- Cart abandoners 7–14d.
- Demo/trial starters no purchase.

**Structure tip:** separate campaigns by temperature — do not mix cold and hot in one ad set.

## Creative Brief Template

Fill per concept before design:

| Field | Content |
|-------|---------|
| **Objective** | Sales / Leads / Traffic |
| **Audience** | Cold / Warm / Hot + definition |
| **Hook (0–3s)** | Pattern interrupt or pain question |
| **Body** | Problem → agitate → solution → proof |
| **CTA** | Single action (Shop Now, Book Call, Learn More) |
| **Placements** | Feed / Stories / Reels — adapt aspect ratio |
| **Proof** | Review, stat, UGC (must be verifiable) |
| **Offer** | Discount, trial, bundle (if any) |

**Placement specs:**

| Placement | Ratio | Notes |
|-----------|-------|-------|
| Feed | 1:1 or 4:5 | Primary text above creative |
| Stories/Reels | 9:16 | Safe zone centre; text minimal |
| Right column | 1.91:1 | Desktop only — lower volume |

## Facebook Pixel Setup Checklist

- [ ] **Events Manager** → create/connect **dataset (Pixel)**
- [ ] Base code on all pages (or partner integration e.g. Shopify)
- [ ] **PageView** firing; test with Meta Pixel Helper
- [ ] Standard events: **ViewContent**, **AddToCart**, **InitiateCheckout**, **Purchase** (e-comm) or **Lead** (forms)
- [ ] **Aggregated Event Measurement** priorities configured (web)
- [ ] Domain verified in Business Settings
- [ ] iOS 14+ — expect under-reporting; plan CAPI
- [ ] Custom conversions for key URLs/events

## Meta CAPI (Conversions API) Guide

**Why:** recover signal lost to browser blocking / iOS ATT.

1. **Dual setup:** Pixel (browser) + CAPI (server) — same `event_id` for deduplication.
2. **Implementation options:** Conversions API Gateway, partner (Shopify, GTM server), direct Graph API from backend.
3. **Send:** `event_name`, `event_time`, `user_data` (hashed email/phone), `custom_data` (value, currency), `event_source_url`.
4. **Deduplication:** match `event_id` from browser payload.
5. **Test:** Events Manager → Test events; confirm **Browser** + **Server** received.
6. **Match quality:** aim for **Good** on customer parameters; improve lead forms to capture email/phone.

Document server endpoint and token storage in `.env` only — never commit tokens.

## Campaign Budget Optimisation (CBO) vs Ad Set Budget (ABO)

| Mode | When to use |
|------|-------------|
| **CBO** | 3+ ad sets, let Meta allocate after learning; scaling phase |
| **ABO** | Strict control per audience/creative test; learning phase with unequal tests |

**Learning:** ~50 optimised events per ad set per week (guideline). Avoid edits that reset learning during first 7 days.

## Creative Testing Framework

Test **one variable** per cell where possible:

| Test type | Variable | Success metric |
|-----------|----------|----------------|
| Hook test | First 3 seconds / thumb-stop | CTR, hold rate |
| Offer test | Price, bundle, trial | CPA / ROAS |
| Audience test | Interest vs LLA vs broad | CPA at target spend |
| Format test | Static vs UGC vs carousel | CPA + thumbstop |

**Structure:** Campaign → 2–4 ad sets (audiences) → 2–3 ads each. Kill losers at 2× target CPA spend with 0 conversions.

## Scaling Playbook

**When to scale**

- Stable CPA/ROAS for 7+ days at ≥ 50% of desired daily budget.
- Frequency < 2.5 cold; < 4 warm (guideline).

**How much**

- Increase budget **15–20%** every 48–72h (CBO), or duplicate winning ad set horizontally.
- Avoid 2× overnight unless launch promo.

**What to watch**

- CPA drift, frequency, CTR decay, comment sentiment, refund rate (e-comm).
- Creative fatigue → refresh hook every 2–4 weeks on cold.

## Primary Text Templates

### Lead generation

```text
Still [pain point]?

[Brand] helps [audience] get [outcome] without [common objection].

✅ [Proof point 1]
✅ [Proof point 2]

Book a free [call/audit] — spots limited this month.

👉 [CTA]
```

### E-commerce product

```text
Meet [Product] — [one-line benefit].

★ [Social proof]
🚚 [Shipping/returns AU]

Tap Shop Now — [offer if real: e.g. 20% off first order].
```

### Service business

```text
Need a trusted [service] in [city]?

Our team has [X years / jobs completed]. Upfront quotes. Licensed & insured.

Message us or tap below to request a callback today.
```

### Retargeting

```text
You looked at [product/service] — still thinking it over?

Here's [incentive: free shipping / consult / bonus] if you complete your [order/booking] by [date].

👇 Pick up where you left off.
```

## Sample Reports the Agent Can Generate

### 1. Performance Dashboard (markdown)

| Metric | 7d | 30d | Target |
|--------|-----|-----|--------|
| Spend | | | |
| Purchases / Leads | | | |
| CPA / ROAS | | | |
| CTR | | | |
| CPM | | | |
| Frequency (cold) | | | |

Plus: top ad sets, creative winners/losers, budget pacing.

### 2. Audience Overlap & Fatigue

- List ad sets with frequency > threshold
- Recommend exclusions (purchasers from cold)
- Proposed consolidation or new creative

### 3. Creative Test Readout

- Hypothesis → result → decision (scale / kill / iterate)
- Next test backlog (3 ideas)

### 4. Tracking & CAPI Audit

- Pixel events firing (Y/N per event)
- CAPI match quality + dedup status
- AEM priority list vs actual events

### 5. Executive Monthly Summary

- Spend vs plan, ROAS/CPA vs target, learnings, next-month structure

## Analysis Frameworks

**Hook rate proxy:** 3s video plays ÷ impressions (video ads).

**Creative fatigue:** CTR ↓ 20%+ week-on-week at stable CPM → refresh creative.

**Full-funnel check:** Meta reported ROAS vs Shopify/GA4 blended — document attribution gap.

## Recommended KPI Targets

| KPI | Prospecting | Retargeting |
|-----|-------------|-------------|
| CTR (link) | 0.8–1.5% | 1.5–3% |
| CPM (AUD) | $8–25 (varies by niche) | $10–30 |
| CPA (leads) | Client-specific | 30–50% lower than cold |
| ROAS (e-comm) | 1.5–2.5× learning; 2.5–4× mature | 4–8× |
| Frequency (7d) | < 2.5 cold | < 4 warm |
| Thumbstop / hold | Benchmark vs account history | +10% vs cold |

## Procedure

1. Confirm objective, offer, geo, monthly budget.
2. Audit Pixel/CAPI or run setup checklist.
3. Map cold / warm / hot campaigns.
4. Fill creative briefs; assign templates.
5. Choose CBO vs ABO; set learning-friendly budgets.
6. Deliver report type + scaling rules + 14-day test plan.

## Pitfalls

- Instant Forms without CRM follow-up → wasted leads.
- Broad + weak creative = expensive learning.
- Editing budgets/ad sets daily resets learning.
- Claiming guaranteed ROAS or discriminating personal attributes (Meta policy).

## Verification

- [ ] Objective matches funnel stage
- [ ] Audiences exclude purchasers on cold
- [ ] Pixel + CAPI test events verified
- [ ] Creative brief complete per ad concept
- [ ] Report includes KPIs vs targets and explicit next tests
