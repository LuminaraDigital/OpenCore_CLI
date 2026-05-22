---
name: icp-research
description: "ICP lead research from Business DNA profiles."
version: 1.0.0
author: Luminara Digital
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [marketing, leads, icp, business-dna, luminara]
    category: marketing
    related_skills: [cold-email-personaliser, luminara-agency]
    config:
      auto_approve_reports:
        description: "Skip CEO approval for research-only outputs"
        default: false
---

# ICP Research Skill

Turn a client's **Business DNA** profile into a ranked list of ~20 real businesses that match the ICP — with fit scores, research notes, and trigger events. Output is handed to the **lead-gen-specialist** employee for outreach.

## When to Use

- CEO or marketing-manager asks for **prospect lists**, **ICP research**, or **target accounts**
- A Business DNA profile exists (client id or `~/.luminara/business_dna/<id>.json`)
- Before cold outreach — run this skill first, then `cold-email-personaliser` per lead

## Prerequisites

- Business DNA loaded: use `read_file` on the profile path or call the Business DNA service export (`export_profile_for_agent`) if available in the workspace
- `web_search` enabled for company discovery and validation
- Optional: `web_extract` for homepage signals (services, locations, tech stack hints)
- Config: `skills.config.auto_approve_reports` — when false, present the list to the CEO before lead-gen sends email

## How to Run

1. **Load ICP** — Parse Business DNA: industry, geography, company size band, pain points, disqualifiers, and ideal triggers (funding, new location, rebrand, ad spend visible, weak reviews).
2. **Build search queries** — 3–5 `web_search` queries from ICP fields (e.g. `"plumber Melbourne 10-20 employees"`, `"dental clinic Perth Google reviews"`).
3. **Collect candidates** — Aim for 30–40 raw names; dedupe by domain.
4. **Enrich each** — For each candidate: website URL, location, rough size signal, one **trigger event** (news, review trend, obvious SEO/ad gap from `web_extract` or search snippets).
5. **Score fit (1–10)** — 10 = perfect ICP match + strong trigger; 1 = poor match. Document scoring rationale in one line per lead.
6. **Rank and trim** — Return top **20** by score; flag all **8+** for CEO review before outreach.
7. **Hand off** — Delegate execution to lead-gen:

   `opencore employees ask lead-gen-specialist "Use the attached ICP research list. Draft outreach only for leads scored 7+. Do not email 8+ without CEO approval."`

## Quick Reference

| Input | Tool / source |
|-------|----------------|
| Client ICP | Business DNA profile (`read_file`) |
| Discovery | `web_search` |
| Site signals | `web_extract` |
| Output owner | `lead-gen-specialist` |

**Output schema (markdown table):**

| Business | Website | Location | Fit (1–10) | Trigger | Notes |
|----------|---------|----------|------------|---------|-------|

Append a short **ICP summary** paragraph (3 sentences) for the lead-gen employee.

## Procedure

### Step 1 — Validate Business DNA

If profile is missing sections (no geography or industry), ask one clarifying question via `clarify` before searching.

### Step 2 — Research loop

For each search batch:

- Run `web_search` with a specific geo + vertical query
- Reject franchises/chains if DNA says "independent only"
- Reject businesses outside service area

### Step 3 — Scoring rubric

| Factor | Weight |
|--------|--------|
| Industry match | High |
| Size / revenue band | High |
| Geography | High |
| Trigger event present | Medium |
| Obvious marketing gap | Medium |

### Step 4 — Deliverable

Save the ranked table with `write_file` under the client workspace (e.g. `research/icp-leads-<date>.md`) and return the path in the chat response.

## Pitfalls

- **Volume over precision** — 20 strong leads beat 100 generic ones; do not pad the list.
- **Stale directories** — Prefer live `web_search` over static CSV dumps unless the user supplies a vetted list.
- **Skipping CEO gate** — Never auto-email 8+ scored leads; flag for review.
- **Shell grep/curl** — Use `web_search` and `web_extract`, not raw shell scraping.

## Verification

- Exactly 20 rows (or fewer if ICP is ultra-narrow — explain why)
- Every row has fit score, trigger, and research note
- All 8+ leads listed in a **CEO review** section at the top
- Handoff instruction included for `lead-gen-specialist`
