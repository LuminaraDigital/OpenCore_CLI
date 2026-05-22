import { dialog, ipcMain } from "electron";
import fs from "node:fs";

import {
  applyGoogleOAuthCredentials,
  deleteApiKey,
  importGoogleOAuthFromJson,
  listApiKeys,
  setApiKey,
  syncKeysToEnvFile,
} from "../auth/api-keys-store.js";

export function registerSecretsHandlers(): void {
  ipcMain.handle("luminara:secrets-list", () => listApiKeys());

  ipcMain.handle(
    "luminara:secrets-set",
    (_event, envVar: string, value: string) => {
      setApiKey(envVar, value);
      return { ok: true };
    }
  );

  ipcMain.handle("luminara:secrets-delete", (_event, envVar: string) => {
    deleteApiKey(envVar);
    return { ok: true };
  });

  ipcMain.handle("luminara:secrets-sync-env", () => {
    syncKeysToEnvFile();
    return { ok: true };
  });

  ipcMain.handle("luminara:secrets-import-google-oauth", async () => {
    const { canceled, filePaths } = await dialog.showOpenDialog({
      title: "Import Google OAuth client JSON",
      properties: ["openFile"],
      filters: [{ name: "JSON", extensions: ["json"] }],
    });
    if (canceled || !filePaths[0]) {
      return { ok: false, error: "No file selected" };
    }
    try {
      const raw = fs.readFileSync(filePaths[0], "utf8");
      const { clientId, clientSecret } = importGoogleOAuthFromJson(raw);
      applyGoogleOAuthCredentials(clientId, clientSecret);
      return { ok: true };
    } catch (err) {
      return {
        ok: false,
        error: err instanceof Error ? err.message : "Import failed",
      };
    }
  });
}
