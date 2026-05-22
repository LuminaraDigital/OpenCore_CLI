---
name: cold-email-personaliser
description: "Personalised cold emails from business research."
version: 1.0.0
author: Luminara Digital
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [marketing, email, outreach, leads, luminara]
    category: marketing
    related_skills: [icp-research, lead-scorer]
---

# Cold Email Personaliser Skill

Research one target business and draft a **single** first-touch email that references a **specific, verifiable observation** — not a template merge-field blast.

## When to Use

- lead-gen-specialist (or CEO) needs a **first-touch email** for one prospect
- Inputs: business name, website URL, and fit notes from `icp-research`
- After a reply arrives, switch to `lead-scorer` + **sales-coach** — not this skill

## Prerequisites

- Business name and website URL (required)
- Fit notes or ICP context (recommended) via `read_file`
- `web_search` and `web_extract` for reviews, news, and on-page issues
- Business DNA brand voice (optional) for tone alignment

## How to Run

1. **Research** (5–10 minutes of agent time, not wall clock):
   - `web_extract` on homepage — note missing meta title, slow offer clarity, broken CTA
   - `web_search` for `"<business name>" reviews` — cite star count or a recent review theme
   - `web_search` for recent news (opening, award, hiring) if any
2. **Pick one hook** — Choose the strongest observation (only one per email).
3. **Draft email** — 80–120 words body; plain language; one clear CTA (15-min call or reply).
4. **Subject lines** — Provide **3** variants (curiosity, direct benefit, observation-led).
5. **PS line** — One sentence, optional social proof or local tie-in.
6. **Quality gate** — If you cannot find a specific observation, stop and report "insufficient research" — do not send a generic email.

Hand off sending to **lead-gen-specialist**; never claim an email was sent unless the user confirms.

## Quick Reference

| Section | Guideline |
|---------|-----------|
| Subject | ≤50 chars each variant; no ALL CAPS |
| Body | You/I voice; one pain + one proof point |
| CTA | Single ask — book or reply |
| PS | Optional; max one sentence |

**Tools:** `web_search`, `web_extract`, `read_file` (fit notes / Business DNA)

## Procedure

### Research checklist

- [ ] Google review score or quote (if local business)
- [ ] One on-page issue (meta, speed mention, outdated copyright)
- [ ] Competitor or ad signal (if visible in search)
- [ ] Recent news (last 90 days) OR explicit "no recent news found"

### Email structure

1. **Opening** — Specific observation (prove you looked)
2. **Bridge** — Tie to a pain the ICP cares about (from Business DNA)
3. **Offer** — One sentence on how Luminara helps (no feature dump)
4. **CTA** — Calendar link placeholder `[BOOKING_LINK]` or "reply YES"

### Output format

Return markdown:

```markdown
## Subject variants
1. ...
2. ...
3. ...

## Email body
...

## PS
...

## Research notes (internal)
- Observation used: ...
- Sources: ...
```

## Pitfalls

- **Fake personalisation** — "I loved your website" with no detail is banned
- **Multiple hooks** — One observation only; otherwise the email feels AI-generated
- **Long emails** — Over 150 words reduces reply rate
- **Legal risk** — No false claims about their performance; cite what you actually saw

## Verification

- Three subject lines present
- Body references a **named** observation (review score, meta issue, news item)
- Research notes section documents sources
- CTA is singular and explicit
