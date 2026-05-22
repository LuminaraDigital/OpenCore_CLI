# Qdrant (vector memory)

Luminara uses Qdrant for **Business DNA semantic search** (`luminara_business_dna` collection) and optional swarm learnings. The blog and Ghost CMS do **not** depend on Qdrant.

## Secrets (never in git)

| Variable | Where to set |
|----------|----------------|
| `QDRANT_URL` | `~/.luminara/.env` only |
| `QDRANT_API_KEY` | `~/.luminara/.env` only |
| `QDRANT_CLUSTER_ID` | Optional reference UUID |

Templates (placeholders only):

- `deploy/luminara-secrets.env.example`
- `deploy/.env.example`

`.gitignore` already excludes `.env`, `**/.env`, `deploy/.env`, and `secrets/`.

## Qdrant Cloud

1. Create cluster in [Qdrant Cloud](https://cloud.qdrant.io).
2. Copy **Cluster URL** (REST port `6333`) and **API key**.
3. Apply locally:

```powershell
# Put only QDRANT_* lines in a file outside the repo, then:
python scripts/apply_qdrant_env.py C:\path\to\your-local-secrets.env
```

4. Restart Luminara desktop or backend.
5. **Business DNA → Ingest memory** creates the collection on first run.

## Verify

```powershell
powershell -ExecutionPolicy Bypass -File scripts/luminara_hardening_check.ps1
```

Or `GET http://127.0.0.1:8742/health/full` — `qdrant.reachable` should be `true`.

## Local dev (no cloud)

```bash
docker run -p 6333:6333 qdrant/qdrant
```

```env
QDRANT_URL=http://127.0.0.1:6333
# leave QDRANT_API_KEY empty
```

## If a key was exposed

Rotate the API key in Qdrant Cloud immediately and update `~/.luminara/.env`. Never paste keys into chat, tickets, or commits.
