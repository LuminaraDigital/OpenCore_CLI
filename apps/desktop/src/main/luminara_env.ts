/**
 * Merge ~/.luminara/.env + encrypted API key store into backend child env.
 */

import fs from "node:fs";
import path from "node:path";

import { readSecretsStore } from "./auth/api-keys-store.js";
import { getLuminaraHome } from "./paths.js";

function parseEnvFile(content: string): Record<string, string> {
  const out: Record<string, string> = {};
  for (const line of content.split(/\r?\n/)) {
    const t = line.trim();
    if (!t || t.startsWith("#")) continue;
    const eq = t.indexOf("=");
    if (eq <= 0) continue;
    const key = t.slice(0, eq).trim();
    let val = t.slice(eq + 1).trim();
    if (
      (val.startsWith('"') && val.endsWith('"')) ||
      (val.startsWith("'") && val.endsWith("'"))
    ) {
      val = val.slice(1, -1);
    }
    if (key && val) out[key] = val;
  }
  return out;
}

/** Env vars to pass into the Python backend process. */
export function buildBackendChildEnv(
  base: NodeJS.ProcessEnv
): NodeJS.ProcessEnv {
  const merged: Record<string, string> = {};
  const home = getLuminaraHome();
  const envPath = path.join(home, ".env");
  if (fs.existsSync(envPath)) {
    Object.assign(merged, parseEnvFile(fs.readFileSync(envPath, "utf8")));
  }
  try {
    Object.assign(merged, readSecretsStore());
  } catch {
    /* before app ready */
  }
  return { ...base, ...merged };
}
