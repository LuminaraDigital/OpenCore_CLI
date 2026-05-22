---
name: lead-scorer
description: "Score sales replies and recommend next actions."
version: 1.0.0
author: Luminara Digital
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [marketing, sales, leads, scoring, luminara]
    category: marketing
    related_skills: [cold-email-personaliser, luminara-agency]
---

# Lead Scorer Skill

Score an inbound **reply email** or **conversation transcript** for conversion probability (1–100), list positive/negative signals, and recommend the **next action** with urgency **hot / warm / cold**.

Primary user: **sales-coach** employee; CEO sees scores **8+** on hot leads.

## When to Use

- New reply to cold outreach
- Sales call transcript uploaded for review
- marketing-manager or CEO asks "how hot is this lead?"
- Before drafting a follow-up — run scorer first, then sales-coach for copy

## Prerequisites

- Full thread text or transcript via `read_file` or pasted in chat
- Optional: original outreach email for context
- Optional: Business DNA for ICP fit weighting

## How to Run

1. **Ingest** — Load complete thread (not truncated); note timestamps if present.
2. **Signal extraction** — Tag positive and negative signals (see rubric).
3. **Score 1–100** — Apply rubric; state confidence (high/medium/low).
4. **Trajectory** — warming / stable / cooling vs prior message if thread history exists.
5. **Urgency** — hot (respond &lt;4h), warm (&lt;24h), cold (nurture sequence)
6. **Next action** — One concrete step (book call, answer objection, break-up email)
7. **Hand off** — For hot (≥75): notify CEO; delegate copy to sales-coach:

   `opencore employees ask sales-coach "Draft next reply for [lead]. Score: N. Signals: ..."`

## Quick Reference

| Score | Urgency | Typical action |
|-------|---------|----------------|
| 75–100 | hot | Book meeting now |
| 40–74 | warm | Handle objection + CTA |
| 1–39 | cold | Nurture or disqualify |

**Tools:** `read_file` (transcript), `memory` (store score if client-specific)

## Procedure

### Positive signals (+)

- Asks about pricing, timeline, or availability
- Mentions internal stakeholder ("I'll loop in my partner")
- Shares specific pain or metric
- Proposes a time to talk
- Fast reply latency

### Negative signals (−)

- "Not interested" / unsubscribe tone
- Generic brush-off ("send info")
- Wrong ICP revealed
- Ghosting after prior warmth
- Competitor already engaged

### Output schema

```markdown
## Conversion score: NN/100 (confidence: high|medium|low)
**Trajectory:** warming | stable | cooling
**Urgency:** hot | warm | cold

### Positive signals
- ...

### Negative signals
- ...

### Recommended next action
One paragraph + optional draft reply outline (3 bullets max)

### CEO review
Required if score ≥ 75: yes/no
```

## Pitfalls

- **Scoring without evidence** — Every score must cite quoted phrases
- **Over-optimism on "send info"** — Cap at 45 unless they named a problem
- **Ignoring thread order** — Cooling trajectory lowers score even if last message is polite
- **Auto-booking** — Scorer recommends; user or sales-coach confirms calendar send

## Verification

- Score present with cited signals
- Urgency aligns with score band
- Single clear next action
- CEO flag set when score ≥ 75
