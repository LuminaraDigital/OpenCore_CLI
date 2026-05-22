#!/usr/bin/env bash
# Build Luminara Desktop FastAPI backend as a single PyInstaller binary.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BACKEND_DIR="$ROOT/apps/backend"
DIST_DIR="$BACKEND_DIR/dist"
VENV_DIR="${BUILD_VENV:-$ROOT/.build/backend-venv}"
SPEC="$BACKEND_DIR/luminara-backend.spec"

echo "==> Luminara backend packager"
echo "    Root: $ROOT"

if [[ ! -d "$VENV_DIR" ]]; then
  echo "==> Creating venv at $VENV_DIR"
  python3 -m venv "$VENV_DIR"
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

echo "==> Installing dependencies"
python -m pip install --upgrade pip wheel
pip install -r "$BACKEND_DIR/requirements.txt"

echo "==> Running PyInstaller"
cd "$BACKEND_DIR"
pyinstaller "$SPEC" --noconfirm --clean

EXE_NAME="luminara-backend"
if [[ "$(uname -s)" == "MINGW"* ]] || [[ "$(uname -s)" == "MSYS"* ]] || [[ -f "$DIST_DIR/${EXE_NAME}.exe" ]]; then
  BINARY="$DIST_DIR/${EXE_NAME}.exe"
else
  BINARY="$DIST_DIR/$EXE_NAME"
fi

if [[ ! -f "$BINARY" ]]; then
  echo "ERROR: Expected binary at $BINARY" >&2
  exit 1
fi

echo "==> Smoke test: GET /health"
export LUMINARA_HOME="${LUMINARA_HOME:-$ROOT/.build/luminara-home-test}"
export HERMES_HOME="$LUMINARA_HOME"
mkdir -p "$LUMINARA_HOME"

"$BINARY" &
BPID=$!
trap 'kill $BPID 2>/dev/null || true' EXIT

for i in $(seq 1 60); do
  if curl -sf "http://127.0.0.1:8742/health" | grep -q '"status":"ok"'; then
    echo "    Health check OK"
    kill "$BPID" 2>/dev/null || true
    trap - EXIT
    exit 0
  fi
  sleep 1
done

echo "ERROR: Backend health check failed after 60s" >&2
kill "$BPID" 2>/dev/null || true
exit 1
