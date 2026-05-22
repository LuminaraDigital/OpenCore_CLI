---
name: kanban-marketing-orchestrator
description: Orchestrate Luminara marketing kanban tasks and dependencies.
version: 1.0.0
author: Luminara Digital
metadata:
  hermes:
    category: marketing
    tags: [kanban, orchestration]
---

# Kanban Marketing Orchestrator Skill

Guides the marketing-manager employee on Hermes/Luminara kanban workflows.

## When to Use

- Multi-step campaigns (weekly intel, lead gen sprints, SEO audits).
- Creating linked task graphs for a client tenant.

## Prerequisites

- Board `luminara-marketing-ops` or client board under `~/.luminara/kanban/boards/`.
- `kanban_list`, `kanban_create`, `kanban_link` tools enabled.

## How to Run

1. Call `kanban_list` to confirm assignee names match employees.yaml.
2. Draw the dependency graph in prose before creating tasks.
3. Never bundle unrelated lanes in one card (SEO, Ads, Lead Gen = separate chains).
4. Parallel lanes stay unlinked unless they share output.
5. Set `tenant=` to the client BusinessDNA profile id.
6. Set workspace to `dir:~/.luminara/tenants/<client_id>/…` per task type.
7. After creation, `kanban_list(tenant=<client_id>)` to verify the graph.
8. Put acceptance criteria in each task body.

## Pitfalls

- Do not mark client-facing work done without human approval.
- Use `kanban_complete` only when output is ready for the approval inbox.

## Verification

- Parent tasks stay `todo` until children complete.
- Synthesis tasks list all upstream parents in `task_links`.
