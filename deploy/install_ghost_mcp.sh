#!/usr/bin/env bash
# Install ghost-mcp-flamby for self-hosted MCP (optional). npx preset needs no install.
set -euo pipefail

INSTALL_DIR="${GHOST_MCP_INSTALL_DIR:-/opt/ghost-mcp-flamby}"
REPO="${GHOST_MCP_REPO:-https://github.com/antoinefamibelle/ghost-mcp-flamby.git}"

if [[ -d "$INSTALL_DIR/.git" ]]; then
  echo "Updating $INSTALL_DIR"
  git -C "$INSTALL_DIR" pull --ff-only
else
  echo "Cloning into $INSTALL_DIR"
  git clone "$REPO" "$INSTALL_DIR"
fi

cd "$INSTALL_DIR"
if command -v npm >/dev/null 2>&1; then
  npm install
  npm run build 2>/dev/null || npm run compile 2>/dev/null || true
fi

ENTRY=""
for candidate in "$INSTALL_DIR/dist/index.js" "$INSTALL_DIR/build/index.js" "$INSTALL_DIR/index.js"; do
  if [[ -f "$candidate" ]]; then
    ENTRY="$candidate"
    break
  fi
done

echo ""
echo "Ghost MCP self-host install complete."
if [[ -n "$ENTRY" ]]; then
  echo "  Entry: $ENTRY"
  echo "  config.yaml:"
  echo "    mcp_servers:"
  echo "      ghost-cms:"
  echo "        command: node"
  echo "        args: [\"$ENTRY\"]"
  echo "        env:"
  echo "          GHOST_API_URL: \"\${GHOST_URL}\""
  echo "          GHOST_ADMIN_API_KEY: \"\${GHOST_ADMIN_API_KEY}\""
  echo "          GHOST_API_VERSION: \"v5.0\""
else
  echo "  Build entry not found — use npx preset instead:"
  echo "    hermes mcp add ghost-cms --preset ghost-cms"
fi
