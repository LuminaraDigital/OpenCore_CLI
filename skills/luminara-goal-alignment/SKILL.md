---
name: luminara-goal-alignment
description: "Trace tasks to company mission via goal stack."
version: 1.0.0
author: Luminara Digital
metadata:
  hermes:
    category: marketing
    tags: [goals, paperclip, alignment, org]
---

# Luminara Goal Alignment Skill

Paperclip-style **goal ancestry** for Luminara agents: every task knows *what* to do and *why*.

## Goal stack

1. **Company mission** — Business DNA `primary_goal` (or Luminara default).
2. **Project goal** — e.g. Outreach sequences, Paid acquisition, Weekly reporting.
3. **Agent goal** — Role (copilot, lead-gen specialist, SEO).
4. **Task** — Current user message or ticket.

The copilot receives this stack in system context automatically. For subagents, pass the same hierarchy in `context` when calling `delegate_task`.

## Discover context (SKILLS.md)

Do not guess procedures. Load the skill that matches the work:

| Work | Skill |
|------|--------|
| Agency / proposals | `luminara-agency` |
| Outreach ops | `luminara-outreach-ops` |
| Employee delegation | `opencore-employees` |
| CEO routing | `opencore-ceo` |

## When to Use

- User asks *why* we are doing something
- Scoping outreach, ads, or SEO work
- Delegating to a specialist employee

## Verification

Before bulk outreach or spend, confirm the action supports the **company mission** and current **project goal**.
