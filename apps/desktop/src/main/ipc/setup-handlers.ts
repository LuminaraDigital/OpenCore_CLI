import { ipcMain, shell } from "electron";

import type { LuminaraBrainTier } from "../../shared/types.js";
import type { BackendManager } from "../backend.js";
import type { OllamaManager } from "../ollama.js";
import type { SetupManager } from "../setup.js";

const API = "http://127.0.0.1:8742";

export function registerSetupHandlers(
  setup: SetupManager,
  ollama: OllamaManager,
  backend: BackendManager
): void {
  ipcMain.handle("luminara:setup-get-state", () => setup.getSetupState());

  ipcMain.handle("luminara:setup-run-bootstrap", () => setup.runBootstrap());

  ipcMain.handle("luminara:setup-install-ollama", async () => {
    if (ollama.hasEmbeddedInstaller()) {
      const result = await ollama.installFromEmbedded();
      return {
        opened: false,
        installed: result.success,
        url: ollama.getInstallUrl(),
        error: result.error,
      };
    }
    const url = ollama.getInstallUrl();
    await shell.openExternal(url);
    return { opened: true, installed: false, url };
  });

  ipcMain.handle(
    "luminara:setup-pull-model",
    async (_event, tier: LuminaraBrainTier) => {
      const tag = ollama.tierToModel(tier);
      let healthy = await backend.pingHealth();
      if (!healthy) {
        await backend.restart();
        healthy = await backend.pingHealth();
      }
      if (healthy) {
        try {
          const resolveRes = await fetch(
            `${API}/setup/resolve-model?model=${encodeURIComponent(tag)}`,
            { signal: AbortSignal.timeout(30_000) }
          );
          if (resolveRes.ok) {
            const resolved = (await resolveRes.json()) as {
              already_installed?: boolean;
              resolved?: string;
            };
            if (resolved.already_installed && resolved.resolved) {
              return {
                success: true,
                model: resolved.resolved,
                error: undefined,
              };
            }
          }
          const res = await fetch(`${API}/setup/pull-model`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ model: tag }),
            signal: AbortSignal.timeout(600_000),
          });
          const text = await res.text();
          let data: {
            success?: boolean;
            model?: string;
            error?: string;
            detail?: unknown;
          } = {};
          try {
            data = JSON.parse(text) as typeof data;
          } catch {
            /* plain text error */
          }
          if (res.ok && data.success !== false) {
            return {
              success: true,
              model: data.model ?? tag,
              error: undefined,
            };
          }
          const errText =
            typeof data.detail === "string"
              ? data.detail
              : data.error || text;
          return { success: false, model: tag, error: errText || `HTTP ${res.status}` };
        } catch (err) {
          const message = err instanceof Error ? err.message : String(err);
          console.warn("[setup] backend pull failed, trying local ollama:", message);
        }
      }
      const result = await ollama.pullModel(tag);
      return { success: result.success, model: result.model, error: result.error };
    }
  );
}
