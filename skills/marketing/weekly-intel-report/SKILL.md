---
name: weekly-intel-report
description: "Weekly GA4 and ads intel with anomaly flags."
version: 1.0.0
author: Luminara Digital
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [marketing, analytics, ga4, reporting, luminara]
    category: marketing
    related_skills: [luminara-agency]
    config:
      auto_approve_reports:
        description: "Send weekly intel without CEO approval when true"
        default: false
---

# Weekly Intelligence Report Skill

Produce the **weekly marketing intelligence report**: what changed across GA4, Google Ads, and Search Console, **why** it likely changed, and **what to do next**. Flag week-on-week anomalies above **15%** on key metrics.

Owned by **analytics-analyst**; ads and SEO specialists act on recommendations.

## When to Use

- Scheduled **Monday intel** or user asks "weekly report" / "what changed last week"
- End of week review for a retained client
- CEO or **marketing-manager** needs a client-ready summary

## Prerequisites

- GA4, Google Ads, and Search Console data — from connectors, cached JSON under the client workspace, or user-pasted exports
- Use `read_file` on cached summaries (e.g. `data/ga4-weekly.json`) when live APIs are unavailable
- `skills.config.auto_approve_reports` in config.yaml — when `true`, deliver final report; when `false`, queue for CEO approval before client send
- Plain-English rule: no unexplained GA4 jargon in client-facing sections

## How to Run

1. **Load data** — `read_file` cached connector exports or ask user to paste last-two-weeks summaries.
2. **Compute WoW deltas** — Sessions, conversions, conversion rate, spend, ROAS, CTR, impressions (GSC), top landing pages.
3. **Anomaly scan** — Flag any metric with **>15%** absolute change week-on-week (note direction ↑↓).
4. **Attribution narrative** — Pick the **most likely** cause per major anomaly (one paragraph, not a brainstorm list).
5. **Actions** — Max 5 prioritised recommendations with owner (`seo-specialist`, `ads-manager`, `content-strategist`).
6. **Approval** — If `auto_approve_reports` is false, prefix with `DRAFT — awaiting approval` and do not imply the client received it.
7. **Optional send** — If approved and email skill/MCP configured, hand off subject + body; otherwise save with `write_file`.

Delegate deep dives: `opencore employees ask ads-manager "Investigate ROAS drop noted in weekly intel."`

## Quick Reference

| Metric bucket | Sources |
|---------------|---------|
| Traffic & conversions | GA4 |
| Paid performance | Google Ads |
| Organic visibility | Search Console |
| Anomaly threshold | 15% WoW |

**Tools:** `read_file`, `write_file`, `terminal` (only to run approved client scripts), `clarify` if data missing

## Procedure

### Report template

```markdown
# Weekly Intelligence — [Client] — [Week ending DATE]

## Executive summary (3 bullets)
- ...

## Anomalies (>15% WoW)
| Metric | Last week | Prior week | Δ% | Likely cause |
|--------|-----------|------------|-----|--------------|

## Channel highlights
### GA4
### Google Ads
### Search Console

## Recommended actions (prioritised)
1. [Owner] Action — expected impact

## Appendix (internal)
- Data files used
- Assumptions
```

### Anomaly rules

- Compare **same weekdays** when possible (partial week distorts)
- Ignore changes on metrics with &lt;30 conversions / week — note "low volume"
- Separate **tracking breaks** (tag fired twice) from real performance shifts

## Pitfalls

- **Listing possibilities** — "Leads dropped because of seasonality, ads, or SEO" is forbidden; pick the best-supported cause
- **Jargon** — Translate metrics for the client section
- **Auto-send without config** — Respect `auto_approve_reports`
- **Invented numbers** — Never fabricate metrics; if data is missing, `clarify` once

## Verification

- Executive summary answers: what changed, why, what next
- All >15% moves appear in the anomaly table
- Client section is jargon-free
- Approval state matches config
- Actions tagged with specialist owner
