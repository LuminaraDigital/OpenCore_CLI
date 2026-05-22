/**
 * User API keys — OS keychain-backed via Electron safeStorage.
 * Syncs selected keys into ~/.luminara/.env for the local backend.
 */

import { app, safeStorage } from "electron";
import fs from "node:fs";
import path from "node:path";

import { getLuminaraHome } from "../paths.js";

const STORE_FILE = "api-keys.enc";

export type ApiKeyEntry = {
  id: string;
  label: string;
  envVar: string;
  description: string;
  category: "ai" | "ads" | "email" | "analytics" | "google" | "other";
  /** Masked value for UI; empty if unset */
  masked?: string;
  isSet: boolean;
  /** password (default) or text for URLs / customer IDs */
  inputType?: "password" | "text";
  placeholder?: string;
};

/** Catalog of keys non-dev users commonly need. */
export const API_KEY_CATALOG: Omit<ApiKeyEntry, "masked" | "isSet">[] = [
  {
    id: "openrouter",
    label: "OpenRouter",
    envVar: "OPENROUTER_API_KEY",
    description: "Powers most cloud AI models when you are not using local Ollama only.",
    category: "ai",
  },
  {
    id: "anthropic",
    label: "Anthropic",
    envVar: "ANTHROPIC_API_KEY",
    description: "Claude models for marketing copy and analysis.",
    category: "ai",
  },
  {
    id: "openai",
    label: "OpenAI",
    envVar: "OPENAI_API_KEY",
    description: "GPT models and embeddings.",
    category: "ai",
  },
  {
    id: "google_ads_dev",
    label: "Google Ads developer token",
    envVar: "GOOGLE_ADS_DEVELOPER_TOKEN",
    description: "Required for live Google Ads data after OAuth (Google Ads API center).",
    category: "google",
  },
  {
    id: "google_ads_customer",
    label: "Google Ads customer ID",
    envVar: "GOOGLE_ADS_CUSTOMER_ID",
    description: "10-digit Ads account ID (no dashes). Applied on next OAuth connect.",
    category: "google",
    inputType: "text",
    placeholder: "1234567890",
  },
  {
    id: "google_ads_login",
    label: "Google Ads login customer ID (optional)",
    envVar: "GOOGLE_ADS_LOGIN_CUSTOMER_ID",
    description: "MCC / manager account ID if you access client accounts through a manager.",
    category: "google",
    inputType: "text",
    placeholder: "9876543210",
  },
  {
    id: "meta_ads",
    label: "Meta Ads",
    envVar: "META_ACCESS_TOKEN",
    description: "Facebook / Instagram ad account access.",
    category: "ads",
  },
  {
    id: "resend",
    label: "Resend API key",
    envVar: "RESEND_API_KEY",
    description: "Primary ESP for approval sends (re_… from resend.com).",
    category: "email",
  },
  {
    id: "resend_from",
    label: "Resend from email",
    envVar: "RESEND_FROM_EMAIL",
    description: "Verified sender domain in Resend (e.g. hello@yourdomain.com).",
    category: "email",
    inputType: "text",
    placeholder: "hello@luminaradigital.io",
  },
  {
    id: "sendgrid",
    label: "SendGrid API key",
    envVar: "SENDGRID_API_KEY",
    description: "Fallback ESP if Resend is not set.",
    category: "email",
  },
  {
    id: "sendgrid_from",
    label: "SendGrid from email",
    envVar: "SENDGRID_FROM_EMAIL",
    description: "Verified sender for SendGrid.",
    category: "email",
    inputType: "text",
    placeholder: "hello@luminaradigital.io",
  },
  {
    id: "mailchimp",
    label: "Mailchimp",
    envVar: "MAILCHIMP_API_KEY",
    description: "Campaign analytics sync in Connectors (not outbound send).",
    category: "email",
  },
  {
    id: "qdrant_url",
    label: "Qdrant URL",
    envVar: "QDRANT_URL",
    description: "Local http://127.0.0.1:6333 or Qdrant Cloud cluster HTTPS URL.",
    category: "other",
    inputType: "text",
    placeholder: "https://….cloud.qdrant.io",
  },
  {
    id: "qdrant",
    label: "Qdrant API key",
    envVar: "QDRANT_API_KEY",
    description: "Cloud cluster secret key (leave blank for local Qdrant).",
    category: "other",
  },
  {
    id: "qdrant_cluster",
    label: "Qdrant cluster ID",
    envVar: "QDRANT_CLUSTER_ID",
    description: "Optional reference (e.g. Luminara Digital base account UUID).",
    category: "other",
    inputType: "text",
    placeholder: "0b6b9907-766d-4ea1-814e-b1cce67099d1",
  },
  {
    id: "google_oauth_id",
    label: "Google OAuth Client ID",
    envVar: "GOOGLE_OAUTH_CLIENT_ID",
    description: "Or import JSON in Google account section below.",
    category: "google",
  },
  {
    id: "google_oauth_secret",
    label: "Google OAuth Client Secret",
    envVar: "GOOGLE_OAUTH_CLIENT_SECRET",
    description: "Paired secret from Google Cloud OAuth client JSON.",
    category: "google",
  },
  {
    id: "gmail_address",
    label: "Gmail address (IMAP/SMTP)",
    envVar: "LUMINARA_GMAIL_ADDRESS",
    description: "Workspace Gmail for outreach send + reply watch (app password below).",
    category: "google",
    inputType: "text",
    placeholder: "you@yourdomain.com",
  },
  {
    id: "gmail_app_password",
    label: "Gmail app password",
    envVar: "LUMINARA_GMAIL_APP_PASSWORD",
    description: "16-char app password from Google Account → Security → App passwords.",
    category: "google",
  },
  {
    id: "tavily",
    label: "Tavily",
    envVar: "TAVILY_API_KEY",
    description: "Web search for agent chat and lead research.",
    category: "analytics",
  },
  {
    id: "firecrawl",
    label: "Firecrawl",
    envVar: "FIRECRAWL_API_KEY",
    description: "Website crawl for research and preflight.",
    category: "analytics",
  },
];

type StorePayload = Record<string, string>;

function storePath(): string {
  return path.join(app.getPath("userData"), STORE_FILE);
}

/** Plaintext secrets for backend env injection (never log return value). */
export function readSecretsStore(): StorePayload {
  return readStore();
}

function readStore(): StorePayload {
  const file = storePath();
  if (!fs.existsSync(file)) return {};
  const buf = fs.readFileSync(file);
  try {
    if (safeStorage.isEncryptionAvailable()) {
      return JSON.parse(safeStorage.decryptString(buf)) as StorePayload;
    }
    return JSON.parse(buf.toString("utf8")) as StorePayload;
  } catch {
    return {};
  }
}

function writeStore(data: StorePayload): void {
  const json = JSON.stringify(data);
  const file = storePath();
  if (safeStorage.isEncryptionAvailable()) {
    fs.writeFileSync(file, safeStorage.encryptString(json));
  } else {
    fs.writeFileSync(file, json, { encoding: "utf8", mode: 0o600 });
  }
}

function mask(value: string): string {
  if (value.length <= 8) return "••••••••";
  return `${value.slice(0, 4)}••••${value.slice(-4)}`;
}

export function listApiKeys(): ApiKeyEntry[] {
  const store = readStore();
  return API_KEY_CATALOG.map((row) => {
    const raw = store[row.envVar] ?? "";
    return {
      ...row,
      isSet: Boolean(raw),
      masked: raw ? mask(raw) : undefined,
    };
  });
}

export function setApiKey(envVar: string, value: string): void {
  const store = readStore();
  const trimmed = value.trim();
  if (!trimmed) {
    delete store[envVar];
  } else {
    store[envVar] = trimmed;
  }
  writeStore(store);
  syncKeysToEnvFile(store);
}

export function deleteApiKey(envVar: string): void {
  setApiKey(envVar, "");
}

function parseEnvFile(content: string): Map<string, string> {
  const map = new Map<string, string>();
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
    map.set(key, val);
  }
  return map;
}

function serializeEnvFile(map: Map<string, string>, original: string): string {
  const lines = original.split(/\r?\n/);
  const seen = new Set<string>();
  const out: string[] = [];

  for (const line of lines) {
    const t = line.trim();
    if (!t || t.startsWith("#")) {
      out.push(line);
      continue;
    }
    const eq = t.indexOf("=");
    if (eq <= 0) {
      out.push(line);
      continue;
    }
    const key = t.slice(0, eq).trim();
    if (map.has(key)) {
      seen.add(key);
      const val = map.get(key)!;
      out.push(val ? `${key}=${val}` : `# ${key}=`);
    } else {
      out.push(line);
    }
  }

  for (const [key, val] of map) {
    if (!seen.has(key) && val) {
      out.push(`${key}=${val}`);
    }
  }

  return out.join("\n").replace(/\n+$/, "") + "\n";
}

/** Merge encrypted keys into ~/.luminara/.env for the Python backend. */
/** Parse Google Cloud OAuth client JSON (web or installed). */
export function importGoogleOAuthFromJson(raw: string): { clientId: string; clientSecret: string } {
  const data = JSON.parse(raw) as {
    web?: { client_id?: string; client_secret?: string };
    installed?: { client_id?: string; client_secret?: string };
  };
  const installed = data.installed;
  const web = data.web;
  if (installed?.client_id && installed?.client_secret) {
    return { clientId: installed.client_id, clientSecret: installed.client_secret };
  }
  if (web?.client_id && web?.client_secret) {
    throw new Error(
      "This JSON is a Web application client. Create an OAuth Desktop client in Google Cloud " +
        "Console instead, add redirect URI http://localhost, then import that JSON."
    );
  }
  throw new Error("Invalid OAuth JSON — expected installed (Desktop) client_id and client_secret");
}

export function applyGoogleOAuthCredentials(clientId: string, clientSecret: string): void {
  const store = readStore();
  store.GOOGLE_OAUTH_CLIENT_ID = clientId.trim();
  store.GOOGLE_OAUTH_CLIENT_SECRET = clientSecret.trim();
  writeStore(store);
  syncKeysToEnvFile(store);
}

/** Map Gmail app password into SMTP/EMAIL vars for backend send + IMAP reply watch. */
export function applyGmailAppPasswordEnvBridge(map: Map<string, string>, data: StorePayload): void {
  const email = (data.LUMINARA_GMAIL_ADDRESS || "").trim();
  const appPass = (data.LUMINARA_GMAIL_APP_PASSWORD || "").replace(/\s+/g, "").trim();
  if (!email || !appPass || !email.includes("@")) {
    return;
  }
  const bridge: Record<string, string> = {
    LUMINARA_GMAIL_ADDRESS: email,
    LUMINARA_GMAIL_APP_PASSWORD: appPass,
    SMTP_HOST: "smtp.gmail.com",
    SMTP_PORT: "587",
    SMTP_USER: email,
    SMTP_PASSWORD: appPass,
    SMTP_FROM: email,
    EMAIL_ADDRESS: email,
    EMAIL_PASSWORD: appPass,
    EMAIL_IMAP_HOST: "imap.gmail.com",
    EMAIL_IMAP_PORT: "993",
    EMAIL_SMTP_HOST: "smtp.gmail.com",
    EMAIL_SMTP_PORT: "587",
  };
  for (const [key, val] of Object.entries(bridge)) {
    map.set(key, val);
  }
}

export function syncKeysToEnvFile(store?: StorePayload): void {
  const data = store ?? readStore();
  const home = getLuminaraHome();
  fs.mkdirSync(home, { recursive: true });
  const envPath = path.join(home, ".env");
  const original = fs.existsSync(envPath) ? fs.readFileSync(envPath, "utf8") : "";
  const map = parseEnvFile(original);

  for (const row of API_KEY_CATALOG) {
    const val = data[row.envVar];
    if (val) {
      map.set(row.envVar, val);
    }
  }

  applyGmailAppPasswordEnvBridge(map, data);

  fs.writeFileSync(envPath, serializeEnvFile(map, original), {
    encoding: "utf8",
    mode: 0o600,
  });
}
