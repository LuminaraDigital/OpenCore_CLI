/**
 * JWT signing secret — stored via Electron safeStorage (OS keychain-backed).
 */

import { app, safeStorage } from "electron";
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";

const SECRET_FILE = "jwt-secret.enc";

function secretPath(): string {
  return path.join(app.getPath("userData"), SECRET_FILE);
}

export function getOrCreateJwtSecret(): string {
  const file = secretPath();
  if (fs.existsSync(file)) {
    const buf = fs.readFileSync(file);
    if (safeStorage.isEncryptionAvailable()) {
      return safeStorage.decryptString(buf);
    }
    return buf.toString("utf8");
  }
  const secret = crypto.randomBytes(48).toString("base64url");
  if (safeStorage.isEncryptionAvailable()) {
    fs.writeFileSync(file, safeStorage.encryptString(secret));
  } else {
    fs.writeFileSync(file, secret, { encoding: "utf8", mode: 0o600 });
  }
  return secret;
}
