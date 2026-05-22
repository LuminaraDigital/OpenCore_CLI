# Pillar 1 — Autonomous content publishing (Ghost CMS)

Publish SEO articles, case studies, and agency insights from **seo-specialist**, **content-strategist**, and **marketing-manager** without opening Ghost Admin.

> **Not** [ghost.build](https://ghost.build/) (Postgres). This is **[Ghost CMS](https://ghost.org/)** (blog).

## VPS setup (Hostinger)

```bash
npm install ghost-cli@latest -g
ghost install --dir /var/www/ghost --db sqlite3
ghost start
```

Point a subdomain (e.g. `blog.luminaradigital.io`) at the VPS and complete Ghost setup in the browser.

## API keys

1. Ghost Admin → **Settings → Integrations** → Add custom integration  
2. Copy **Admin API key** and **Content API key**  
3. Add to `~/.luminara/.env` (rotate after testing):

```env
GHOST_URL=https://blog.luminaradigital.io
GHOST_ADMIN_API_KEY=<id>:<secret>
GHOST_CONTENT_API_KEY=<content-key>
```

## Agent surfaces

| Surface | Purpose |
|---------|---------|
| Skill `ghost-publisher` | Instructions + visibility/tags/SEO rules |
| Tool `ghost_publish` | `create`, `draft`, `publish`, `schedule`, `update`, `list`, `get` |
| Script `skills/ghost-publisher/scripts/publish_post.py` | Shell/CI publish |

Enable the **skills** toolset (includes `ghost_publish`) for employees that publish.

## Employee souls

Template updates live in `employees.yaml.example`. Copy to `~/.luminara/employees.yaml` or merge:

- **seo-specialist** — load `ghost-publisher`; case studies `public`, playbooks `members`  
- **content-strategist** — draft via `ghost_publish` before live publish  
- **marketing-manager** — delegate write → Ghost publish  

## Example tool call

```json
{
  "action": "publish",
  "title": "How Melbourne clinics win local SEO",
  "html": "<p>...</p>",
  "tags": ["SEO", "healthcare", "melbourne"],
  "visibility": "public",
  "meta_title": "Melbourne clinic local SEO guide",
  "meta_description": "Practical steps for Maps, reviews, and AEO."
}
```

## ROI workflow

Research (`seo-aeo-geo`) → write → **`ghost_publish` draft** → approval → **publish/schedule** → `list` to confirm URL → track in analytics / weekly intel.

## Autonomous cadence (HEARTBEAT.md)

Enable the three Ghost tasks in `~/.luminara/HEARTBEAT.md` — see **`docs/HEARTBEAT_GHOST_CONTENT.md`**. No manual cron UI; the backend syncs schedules and runs agent turns automatically.

## Code

- `services/ghost_cms/client.py` — Admin API JWT + httpx  
- `tools/ghost_cms_tool.py` — agent tool  
- `skills/ghost-publisher/SKILL.md`  

Tests: `tests/skills/test_ghost_publisher_skill.py`
