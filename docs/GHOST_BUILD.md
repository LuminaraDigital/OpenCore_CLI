# Ghost.build integration (optional)

> **Not Ghost CMS.** Blog publishing uses skill `ghost-publisher` and tool `ghost_publish` — see `docs/GHOST_CMS_PUBLISHING.md`.

[Luminara](.) keeps **SQLite by default** (`~/.luminara/desktop/luminara.db`). Ghost.build adds **optional** managed Postgres for forks, previews, and agent experiments — nothing changes until you set `LUMINARA_DATABASE_URL`.

## Install Ghost CLI

```bash
# macOS / Linux / WSL
curl -fsSL https://install.ghost.build | sh

# Windows PowerShell
irm https://install.ghost.build/install.ps1 | iex

ghost login
```

### Windows: Ghost CMS vs ghost.build

If you previously installed **Ghost CMS** via npm (`ghost-cli`), `ghost` on PATH is the **blog** CLI — not Timescale ghost.build. Symptoms: `Unrecognized command: 'list'`, or version shows `Ghost-CLI 1.x`.

**Fix (recommended):** use the official installer (puts `ghost.exe` in `%LOCALAPPDATA%\Programs\Ghost\`):

```powershell
irm https://install.ghost.build/install.ps1 | iex
ghost login
```

**Or** point Luminara at the binary explicitly (in `~/.luminara/.env`):

```env
GHOST_CLI=C:\Users\YOU\AppData\Local\Programs\Ghost\ghost.exe
```

OpenCore resolves ghost.build before bare `ghost` on PATH and surfaces `ghost-cms-conflict` in **Settings → Ghost.build** when only ghost-cli is found.

Docs: https://ghost.build/docs/

## Desktop UI

**Settings → Ghost.build Postgres**

- Check CLI + auth status  
- **Create luminara-main** — provision registered main DB  
- **Fork snapshot** — instant copy for safe testing  
- **Env snippet** — writes `~/.luminara/ghost_connection.env.snippet` (you merge into `.env` manually)  
- List / delete non-main databases  

## API (local backend)

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/ghost/status` | CLI, auth, registry, current DB backend |
| GET | `/ghost/databases` | `ghost list` |
| POST | `/ghost/create-main` | Create `luminara-main` if missing |
| POST | `/ghost/fork` | Fork main or named source |
| GET | `/ghost/connect/{name}` | Connection string for SQLAlchemy |
| POST | `/ghost/connect/{name}/snippet` | Write env snippet file |
| POST | `/ghost/delete` | Drop fork (`confirm: true`) |
| GET | `/ghost/mcp-snippet` | Cursor MCP config hint |

## Upgrade to Postgres (opt-in)

1. `ghost login`  
2. In app: **Create luminara-main**  
3. Copy `LUMINARA_DATABASE_URL=postgresql+psycopg2://...` into `~/.luminara/.env`  
4. `pip install psycopg2-binary` (see `apps/backend/requirements.txt` note)  
5. Restart backend — `init_db()` creates tables on Postgres  

SQLite continues to work if you never set the env var.

## 10× workflows

| Workflow | Ghost command / Luminara |
|----------|---------------------------|
| Safe agent on prod-shaped data | `POST /ghost/fork` before experiments |
| PR preview backend | Fork → point preview at fork URL |
| Schema A/B test | Fork twice, run migrations on each |
| Undo bad migration | Fork from earlier state, swap URL |
| Agent scratch DB | `ghost create --name scratch-…` (outside app registry) |
| Cursor MCP | `ghost init` or `/ghost/mcp-snippet` |

## Registry file

`~/.luminara/ghost_registry.json` tracks `main_database`, recent forks — separate from Ghost’s own `~/.config/ghost`.

## Code

- `services/ghost_build/cli.py` — subprocess wrapper  
- `services/ghost_build/registry.py` — Luminara registry  
- `apps/backend/app/services/ghost_service.py` — orchestration  
- `apps/backend/app/api/ghost.py` — routes  

Health check includes a small `ghost` block (`/diagnostics/health-check`).
