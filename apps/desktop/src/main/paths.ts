/** Resolve repo / app paths from the main process. */

import { app } from "electron";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

/** Monorepo root (OpenCore_CLI) — dev only; packaged app uses PyInstaller binary. */
export function getRepoRoot(): string {
  if (app.isPackaged) {
    return app.getAppPath();
  }
  // dist/main → desktop → apps → repo
  return path.resolve(__dirname, "..", "..", "..", "..");
}

export function getBackendDir(): string {
  return path.join(getRepoRoot(), "apps", "backend");
}

/** PyInstaller one-file binary shipped in extraResources (production). */
export function getPackagedBackendBinary(): string | null {
  if (!app.isPackaged) return null;
  const name = process.platform === "win32" ? "luminara-backend.exe" : "luminara-backend";
  const candidate = path.join(process.resourcesPath, "backend", name);
  return fs.existsSync(candidate) ? candidate : null;
}

/** Windows Ollama installer sidecar (offline first-run). */
export function getEmbeddedOllamaInstaller(): string | null {
  if (process.platform !== "win32") return null;
  const candidate = path.join(process.resourcesPath, "installers", "OllamaSetup.exe");
  return fs.existsSync(candidate) ? candidate : null;
}

export function getLuminaraHome(): string {
  return (
    process.env.LUMINARA_HOME ||
    process.env.OPENCORE_HOME ||
    process.env.HERMES_HOME ||
    path.join(app.getPath("home"), ".luminara")
  );
}

export function getAppStatePath(): string {
  return path.join(getLuminaraHome(), "app_state.json");
}

export function getPreloadPath(): string {
  return path.join(__dirname, "..", "preload", "index.js");
}

export function getRendererUrl(isDev: boolean): string {
  if (isDev) {
    const port = process.env.VITE_DEV_SERVER_PORT || "5173";
    return `http://127.0.0.1:${port}`;
  }
  return path.join(__dirname, "..", "renderer", "index.html");
}

export function getIconPath(): string {
  const desktopRoot = app.isPackaged
    ? path.join(process.resourcesPath, "..")
    : path.join(getRepoRoot(), "apps", "desktop");
  const candidates = [
    path.join(desktopRoot, "build", "icon.png"),
    path.join(desktopRoot, "public", "logo-mark.png"),
    path.join(getRepoRoot(), "build-resources", "icons", "icon.png"),
    path.join(getRepoRoot(), "apps", "desktop", "build", "icon.png"),
  ];
  for (const p of candidates) {
    if (fs.existsSync(p)) return p;
  }
  return candidates[candidates.length - 1];
}
