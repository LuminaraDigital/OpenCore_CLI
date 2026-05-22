# Pillar 7 — Ghost MCP Server Integration

Ghost becomes a **first-class MCP tool surface** in OpenCore: 47 tools for posts, members, tags, tiers, newsletters, webhooks, and more — without custom Hermes tool code per operation.

Package: [`@antoinefamibelle/ghost-mcp`](https://www.npmjs.com/package/@antoinefamibelle/ghost-mcp) (repo: [ghost-mcp-flamby](https://github.com/antoinefamibelle/ghost-mcp-flamby)).

## Prerequisites

In `~/.luminara/.env`:

```bash
GHOST_URL=https://blog.luminaradigital.io
GHOST_ADMIN_API_KEY=<id:secret>
```

Ghost MCP expects `GHOST_API_URL` — OpenCore maps it from `GHOST_URL` automatically.

## Option A — npx (recommended)

Add to `~/.luminara/config.yaml` (or project `cli-config.yaml`):

```yaml
mcp_servers:
  ghost-cms:
    command: npx
    args: ["-y", "@antoinefamibelle/ghost-mcp"]
    env:
      GHOST_API_URL: "${GHOST_URL}"
      GHOST_ADMIN_API_KEY: "${GHOST_ADMIN_API_KEY}"
      GHOST_API_VERSION: "v5.0"
    timeout: 120
    connect_timeout: 60
    supports_parallel_tool_calls: true
```

One-shot CLI:

```bash
hermes mcp add ghost-cms --preset ghost-cms
```

Or Python:

```bash
python -c "from services.ghost_cms.mcp_setup import ensure_ghost_mcp_server; print(ensure_ghost_mcp_server())"
```

Verify:

```bash
hermes mcp test ghost-cms
hermes mcp list
```

Restart `hermes` / `luminara` CLI or gateway so MCP tools are discovered (`model_tools` import registers them).

## Option B — Self-host on VPS

```bash
git clone https://github.com/antoinefamibelle/ghost-mcp-flamby /opt/ghost-mcp-flamby
cd /opt/ghost-mcp-flamby
npm install
npm run build
```

Point `mcp_servers.ghost-cms` at the built entry (adjust path after `npm run build`):

```yaml
mcp_servers:
  ghost-cms:
    command: node
    args: ["/opt/ghost-mcp-flamby/dist/index.js"]
    env:
      GHOST_API_URL: "${GHOST_URL}"
      GHOST_ADMIN_API_KEY: "${GHOST_ADMIN_API_KEY}"
      GHOST_API_VERSION: "v5.0"
```

See `deploy/install_ghost_mcp.sh` for a helper script.

## HTTP / SSE URL

The upstream server uses **stdio** transport (`npx @antoinefamibelle/ghost-mcp`). If you deploy an HTTP/SSE wrapper, set:

```yaml
mcp_servers:
  ghost-cms:
    url: https://your-host/mcp
    headers:
      Authorization: "Bearer ${GHOST_MCP_HTTP_TOKEN}"
```

That path is optional and not shipped by the npm package.

## Example conversations

Once connected, the agent can call MCP tools directly:

- *List my last 5 Ghost posts and which are members-only*
- *Create a post titled "The Luminara AI Stack" with tag agency and publish*
- *How many paid members joined in the last 7 days?*

Built-in MCP prompts: `summarize-post`, `content-audit`.

## vs built-in Ghost tools

| Surface | Use when |
|---------|----------|
| `ghost_publish` / `ghost_seo` / `ghost_monetisation` | Luminara workflows, cron, employees |
| **ghost-cms MCP** | Full Admin API in chat (members, tiers, webhooks, bulk browse) |

Keep both: MCP for interactive ops; native tools for deterministic automation.

## Tool discovery

MCP tools appear as toolset `mcp_ghost_cms` (sanitized server name). Enabled on CLI by default with other MCP servers. Disable per platform in `platform_toolsets` with `no_mcp` if needed.

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Server not connected | `hermes mcp test ghost-cms` |
| Missing tools after add | Restart session; ensure `discover_mcp_tools()` ran |
| Auth errors | Re-copy Admin API key; check `GHOST_URL` has no trailing slash issues |
| npx slow on VPS | Use self-hosted `node dist/index.js` |

## Related docs

- Pillars 1–6: `docs/GHOST_CMS_PUBLISHING.md`, `GHOST_MEMBER_WEBHOOKS.md`, `GHOST_MONETISATION.md`, `GHOST_SEO_FEED.md`, `CONTENT_ASSIGNMENT.md`
- Hermes MCP: `website/docs/user-guide/features/mcp.md`
