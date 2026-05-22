#!/usr/bin/env bash
# Build and package the Claw Code (claw) binary for Luminara Desktop.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BIN_DIR="$ROOT/runtime/bin"
REPO_URL="${CLAW_CODE_REPO:-https://github.com/ultraworkers/claw-code.git}"
CLAW_REF="${CLAW_CODE_REF:-main}"

echo "==> Luminara Claw Code packager"
echo "    Output: $BIN_DIR"

mkdir -p "$BIN_DIR"

BUILD_DIR="${CLAW_BUILD_DIR:-$ROOT/.build/claw-code}"
if [[ ! -d "$BUILD_DIR/.git" ]]; then
  echo "==> Cloning $REPO_URL"
  git clone --depth 1 --branch "$CLAW_REF" "$REPO_URL" "$BUILD_DIR"
fi

if [[ -d "$BUILD_DIR/rust" ]]; then
  CARGO_DIR="$BUILD_DIR/rust"
elif [[ -f "$BUILD_DIR/Cargo.toml" ]]; then
  CARGO_DIR="$BUILD_DIR"
else
  echo "ERROR: Could not find Rust project in $BUILD_DIR" >&2
  exit 1
fi

echo "==> cargo build --release"
(
  cd "$CARGO_DIR"
  cargo build --release
)

SRC="$CARGO_DIR/target/release/claw"
if [[ ! -f "$SRC" ]]; then
  SRC="$CARGO_DIR/target/release/claw-code"
fi
if [[ ! -f "$SRC" ]]; then
  echo "ERROR: claw binary not found after build" >&2
  exit 1
fi

DEST="$BIN_DIR/claw"
cp "$SRC" "$DEST"
chmod +x "$DEST"

if command -v strip &>/dev/null; then
  strip "$DEST" || true
fi

echo "==> claw doctor"
"$DEST" doctor || "$DEST" --help || true

ls -lh "$DEST"
echo "Done. Binary ready at $DEST"
