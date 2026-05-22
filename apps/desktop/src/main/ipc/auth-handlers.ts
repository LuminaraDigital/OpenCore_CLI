/**
 * Client portal session + JWT secret IPC.
 */

import { ipcMain, safeStorage } from "electron";
import fs from "node:fs";
import path from "node:path";
import { app } from "electron";

import { getOrCreateJwtSecret } from "../auth/jwt-secret.js";

const SESSION_FILE = "client-session.enc";

function sessionPath(): string {
  return path.join(app.getPath("userData"), SESSION_FILE);
}

type StoredSession = {
  token: string;
  profileId: string;
  businessName: string;
  email: string;
};

function readSession(): StoredSession | null {
  const file = sessionPath();
  if (!fs.existsSync(file)) return null;
  try {
    const buf = fs.readFileSync(file);
    const raw =
      safeStorage.isEncryptionAvailable()
        ? safeStorage.decryptString(buf)
        : buf.toString("utf8");
    return JSON.parse(raw) as StoredSession;
  } catch {
    return null;
  }
}

function writeSession(session: StoredSession | null): void {
  const file = sessionPath();
  if (!session) {
    if (fs.existsSync(file)) fs.unlinkSync(file);
    return;
  }
  const json = JSON.stringify(session);
  if (safeStorage.isEncryptionAvailable()) {
    fs.writeFileSync(file, safeStorage.encryptString(json));
  } else {
    fs.writeFileSync(file, json, { encoding: "utf8", mode: 0o600 });
  }
}

export function registerAuthHandlers(getJwtSecretForBackend: () => string): void {
  getJwtSecretForBackend(); // ensure secret exists at registration

  ipcMain.handle("luminara:auth-get-jwt-secret", () => getOrCreateJwtSecret());

  ipcMain.handle("luminara:auth-save-session", (_e, session: StoredSession) => {
    writeSession(session);
    return { ok: true };
  });

  ipcMain.handle("luminara:auth-get-session", () => readSession());

  ipcMain.handle("luminara:auth-clear-session", () => {
    writeSession(null);
    return { ok: true };
  });

  ipcMain.handle("luminara:auth-is-logged-in", () => Boolean(readSession()?.token));
}

export type { StoredSession };
