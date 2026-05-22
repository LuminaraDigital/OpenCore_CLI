# Teable-inspired workspace tables (Luminara-native)

We do **not** embed [Teable](https://github.com/teableio/teable). We borrow the *product ideas* and map them onto data you already own.

## What we stole (concepts only)

| Teable idea | Luminara mapping |
|-------------|------------------|
| Spreadsheet views | `GET /workspace/tables/{id}` — columns + rows from SQLite + send log |
| Linked records | Lead id ↔ approvals ↔ `email_outreach_log.jsonl` rows |
| Filters / views | Existing `POST /leads/segment` + saved campaign roll-up table |
| Roll-ups | `campaigns` table: counts per `campaign_id` from real lead metadata |
| Agent on data | Copilot can call segment, bulk-apply, campaign analytics, and table APIs |

## Tables (live data only)

- **leads** — pipeline rows from `leads` table
- **approvals** — pending + history from `approvals` table
- **outreach_sends** — `~/.luminara/governance/email_outreach_log.jsonl`
- **campaigns** — aggregated from lead metadata (no invented campaigns)

## Honest data policy

- Default: `LUMINARA_USE_FIXTURES=0` (backend), no `VITE_LUMINARA_DEMO` (desktop)
- Connectors sync fails clearly when not authenticated instead of injecting GA4/Ads fixtures
- UI empty states when API returns zero rows — no mock fallback unless demo mode is on

## Optional demo mode (screenshots only)

```bash
# Backend
set LUMINARA_USE_FIXTURES=1

# Desktop build
set VITE_LUMINARA_DEMO=1
```

## API

```
GET  /workspace/tables
GET  /workspace/tables/{table_id}?profile_id=...&limit=500
```

Implementation: `services/luminara_tables/registry.py`, `apps/backend/app/api/workspace_tables.py`.
