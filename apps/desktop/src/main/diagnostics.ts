/**
 * System diagnostics collection and redacted export for support.
 */

import { app } from "electron";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

import type { BackendManager } from "./backend.js";
import type { OllamaManager } from "./ollama.js";
import { getLuminaraHome } from "./paths.js";

export type HealthIndicator = "ok" | "warn" | "error";

export type DiagnosticsReport = {
  collected_at: string;
  app_version: string;
  electron_version: string;
  node_version: string;
  platform: NodeJS.Platform;
  arch: string;
  os_release: string;
  total_ram_gb: number;
  free_ram_gb: number;
  cpu_count: number;
  ollama_version: string | null;
  ollama_running: boolean;
  ollama_models_installed: string[];
  python_version: string | null;
  fastapi_running: boolean;
  fastapi_version: string | null;
  qdrant_running: boolean;
  sqlite_path: string | null;
  sqlite_size_mb: number | null;
  luminara_home_path: string;
  profile_count: number;
  last_report_date: string | null;
  connectors_connected: number;
  health: {
    ollama: HealthIndicator;
    fastapi: HealthIndicator;
    qdrant: HealthIndicator;
    sqlite: HealthIndicator;
    model: HealthIndicator;
    connectors: HealthIndicator;
  };
  recent_errors: string[];
  backend_health?: Record<string, unknown>;
};

const SECRET_PATTERNS: Array<[RegExp, string]> = [
  [/api[_-]?key["']?\s*[:=]\s*\S+/gi, "api_key=[REDACTED]"],
  [/Bearer\s+[A-Za-z0-9._-]+/gi, "Bearer [REDACTED]"],
  [/sk-[A-Za-z0-9]{8,}/g, "[REDACTED]"],
  [/ya29\.[A-Za-z0-9._-]+/g, "[REDACTED]"],
  [/AIza[0-9A-Za-z_-]{20,}/g, "[REDACTED]"],
  [/-----BEGIN[A-Z ]+PRIVATE KEY-----[\s\S]*?-----END[A-Z ]+PRIVATE KEY-----/g, "[REDACTED_PRIVATE_KEY]"],
];

export function redactSensitiveData(input: string): string {
  let out = input;
  for (const [pattern, repl] of SECRET_PATTERNS) {
    if (typeof repl === "string") {
      out = out.replace(pattern, repl);
    }
  }
  return out;
}

function redactObject<T>(value: T): T {
  if (typeof value === "string") {
    return redactSensitiveData(value) as T;
  }
  if (Array.isArray(value)) {
    return value.map((v) => redactObject(v)) as T;
  }
  if (value && typeof value === "object") {
    const out: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(value)) {
      out[k] = redactObject(v);
    }
    return out as T;
  }
  return value;
}

function readRecentErrors(home: string, limit = 10): string[] {
  const errorsPath = path.join(home, "logs", "errors.log");
  if (!fs.existsSync(errorsPath)) {
    const agentPath = path.join(home, "logs", "agent.log");
    if (!fs.existsSync(agentPath)) return [];
    return tailLines(agentPath, limit * 3)
      .filter((l) => /error|exception|traceback/i.test(l))
      .slice(0, limit)
      .map(redactSensitiveData);
  }
  return tailLines(errorsPath, limit).map(redactSensitiveData);
}

function tailLines(filePath: string, n: number): string[] {
  try {
    const text = fs.readFileSync(filePath, "utf-8");
    const lines = text.split(/\r?\n/).filter(Boolean);
    return lines.slice(-n);
  } catch {
    return [];
  }
}

function sqliteInfo(home: string): { path: string | null; size_mb: number | null } {
  const dbPath = path.join(home, "desktop", "luminara.db");
  if (!fs.existsSync(dbPath)) return { path: null, size_mb: null };
  const stat = fs.statSync(dbPath);
  return { path: dbPath, size_mb: Math.round((stat.size / 1024 / 1024) * 100) / 100 };
}

function countProfiles(home: string): number {
  const dnaDir = path.join(home, "business_dna");
  if (!fs.existsSync(dnaDir)) return 0;
  try {
    return fs.readdirSync(dnaDir).filter((f) => f.endsWith(".json")).length;
  } catch {
    return 0;
  }
}

export async function collectDiagnostics(
  backend: BackendManager,
  ollama: OllamaManager
): Promise<DiagnosticsReport> {
  const home = getLuminaraHome();
  const ollamaStatus = await ollama.getStatus();
  const backendStatus = backend.getStatus(await backend.pingHealth());
  const { path: sqlite_path, size_mb: sqlite_size_mb } = sqliteInfo(home);

  let backend_health: Record<string, unknown> | undefined;
  let qdrant_running = false;
  let fastapi_version: string | null = null;
  let last_report_date: string | null = null;
  let connectors_connected = 0;

  if (backendStatus.healthy) {
    try {
      const res = await fetch(`${backend.getUrl()}/diagnostics/health-check`, {
        signal: AbortSignal.timeout(8000),
      });
      if (res.ok) {
        backend_health = (await res.json()) as Record<string, unknown>;
        fastapi_version = String(backend_health.version ?? "1.0.0");
        qdrant_running = Boolean(
          (backend_health.qdrant as { reachable?: boolean })?.reachable ??
            backend_health.qdrant
        );
      }
    } catch {
      /* ignore */
    }

    try {
      const rep = await fetch(`${backend.getUrl()}/intelligence/latest-report`, {
        signal: AbortSignal.timeout(5000),
      });
      if (rep.ok) {
        const data = (await rep.json()) as { created_at?: string };
        last_report_date = data.created_at ?? null;
      }
    } catch {
      /* no report */
    }

    try {
      const conn = await fetch(`${backend.getUrl()}/connectors/status?profile_id=default`, {
        signal: AbortSignal.timeout(5000),
      });
      if (conn.ok) {
        const data = (await conn.json()) as {
          connectors?: Array<{ auth_status?: string }>;
        };
        connectors_connected = (data.connectors ?? []).filter((c) =>
          ["connected", "demo"].includes(c.auth_status ?? "")
        ).length;
      }
    } catch {
      /* ignore */
    }
  }

  const freeRam = os.freemem() / 1024 ** 3;
  const totalRam = os.totalmem() / 1024 ** 3;

  const health = {
    ollama: ollamaStatus.running ? "ok" : ollamaStatus.installed ? "warn" : "error",
    fastapi: backendStatus.healthy ? "ok" : backendStatus.running ? "warn" : "error",
    qdrant: qdrant_running ? "ok" : "warn",
    sqlite: sqlite_path ? "ok" : "warn",
    model: ollamaStatus.luminaraBrainInstalled ? "ok" : "warn",
    connectors: connectors_connected >= 2 ? "ok" : connectors_connected >= 1 ? "warn" : "error",
  } satisfies DiagnosticsReport["health"];

  return {
    collected_at: new Date().toISOString(),
    app_version: app.getVersion(),
    electron_version: process.versions.electron,
    node_version: process.versions.node,
    platform: process.platform,
    arch: process.arch,
    os_release: os.release(),
    total_ram_gb: Math.round(totalRam * 10) / 10,
    free_ram_gb: Math.round(freeRam * 10) / 10,
    cpu_count: os.cpus().length,
    ollama_version: ollamaStatus.binaryPath ?? null,
    ollama_running: ollamaStatus.running,
    ollama_models_installed: ollamaStatus.models,
    python_version: process.env.PYTHON_VERSION ?? null,
    fastapi_running: backendStatus.healthy,
    fastapi_version,
    qdrant_running,
    sqlite_path,
    sqlite_size_mb,
    luminara_home_path: home,
    profile_count: countProfiles(home),
    last_report_date,
    connectors_connected,
    health,
    recent_errors: readRecentErrors(home),
    backend_health,
  };
}

export async function exportDiagnostics(
  report: DiagnosticsReport,
  filePath: string
): Promise<void> {
  const redacted = redactObject(report);
  const json = JSON.stringify(redacted, null, 2);
  await fs.promises.writeFile(filePath, json, "utf-8");
}
