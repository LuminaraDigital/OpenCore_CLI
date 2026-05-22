# Luminara Desktop

Electron shell for Luminara — manages the local FastAPI backend, Ollama, and first-run setup.

## Prerequisites

- Node.js 20+
- Python 3.11+ with `apps/backend` deps (`pip install -e ".[desktop-backend,business-dna]"` from repo root)
- [Ollama](https://ollama.com) (optional for local models)

## Development

```bash
cd apps/desktop
npm install
npm run dev
```

This runs Vite on `http://127.0.0.1:5173`, compiles main/preload to `dist/`, and opens Electron. The main process spawns the FastAPI API on `http://127.0.0.1:8742`.

## Build installer

```bash
npm run build
npm run dist:win   # NSIS on Windows
```

## Branding

Place the gold Luminara logo at `build/icon.png` (used for window icon, favicon via `public/logo.png`, and installers).

## Architecture

| Process | Role |
|---------|------|
| Main | Backend spawn, Ollama, setup, updater, IPC |
| Preload | `window.luminara` bridge |
| Renderer | React UI → REST `127.0.0.1:8742` only |
