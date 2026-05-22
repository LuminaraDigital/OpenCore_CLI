import { BrowserWindow, dialog, ipcMain } from "electron";
import fs from "node:fs";

import {
  collectDiagnostics,
  exportDiagnostics,
  type DiagnosticsReport,
} from "../diagnostics.js";
import type { BackendManager } from "../backend.js";
import type { OllamaManager } from "../ollama.js";
import { getLuminaraHome } from "../paths.js";

export function registerDiagnosticsHandlers(
  backend: BackendManager,
  ollama: OllamaManager
): void {
  ipcMain.handle("luminara:diagnostics-collect", async (): Promise<DiagnosticsReport> => {
    return collectDiagnostics(backend, ollama);
  });

  ipcMain.handle(
    "luminara:diagnostics-export",
    async (_e, report: DiagnosticsReport) => {
      const win = BrowserWindow.getFocusedWindow();
      const save = win
        ? await dialog.showSaveDialog(win, {
            title: "Export diagnostics report",
            defaultPath: `luminara-diagnostics-${Date.now()}.json`,
            filters: [{ name: "JSON", extensions: ["json"] }],
          })
        : await dialog.showSaveDialog({
            title: "Export diagnostics report",
            defaultPath: `luminara-diagnostics-${Date.now()}.json`,
            filters: [{ name: "JSON", extensions: ["json"] }],
          });
      if (save.canceled || !save.filePath) {
        return { error: "Save cancelled" };
      }
      await exportDiagnostics(report, save.filePath);
      return { savedTo: save.filePath };
    }
  );

  ipcMain.handle("luminara:repair-runtime", async () => {
    await backend.restart();
    const status = await ollama.getStatus();
    if (!status.running && status.installed) {
      try {
        const { spawn } = await import("node:child_process");
        if (status.binaryPath) {
          spawn(status.binaryPath, ["serve"], {
            detached: true,
            stdio: "ignore",
          }).unref();
        }
      } catch {
        /* best effort */
      }
    }
    await fetch(`${backend.getUrl()}/diagnostics/repair-runtime`, {
      method: "POST",
      signal: AbortSignal.timeout(30_000),
    }).catch(() => undefined);
    return collectDiagnostics(backend, ollama);
  });

  ipcMain.handle(
    "luminara:repair-pull-model",
    async (_e, tier: "fast" | "balanced" | "best" = "balanced") => {
      const tags: Record<string, string> = {
        fast: "luminara-brain-fast",
        balanced: "luminara-brain",
        best: "luminara-brain-best",
      };
      const model = tags[tier] ?? tags.balanced;
      const status = await ollama.getStatus();
      if (!status.binaryPath) {
        return { success: false, error: "Ollama not installed" };
      }
      const { spawn } = await import("node:child_process");
      return new Promise<{ success: boolean; model?: string; error?: string }>((resolve) => {
        const proc = spawn(status.binaryPath!, ["pull", model], { stdio: "pipe" });
        proc.on("close", (code) => {
          resolve(
            code === 0
              ? { success: true, model }
              : { success: false, error: `ollama pull exited ${code}` }
          );
        });
        proc.on("error", (err) => resolve({ success: false, error: err.message }));
      });
    }
  );

  ipcMain.handle(
    "luminara:diagnostics-rebuild-memory",
    async (_e, profileId: string) => {
      const res = await fetch(
        `${backend.getUrl()}/business-dna/${encodeURIComponent(profileId)}/ingest-memory`,
        { method: "POST", signal: AbortSignal.timeout(120_000) }
      );
      if (!res.ok) {
        const text = await res.text();
        return { success: false, error: text };
      }
      return { success: true, detail: await res.json() };
    }
  );

  ipcMain.handle(
    "luminara:diagnostics-reset-profile",
    async (_e, profileId: string) => {
      const res = await fetch(`${backend.getUrl()}/diagnostics/reset-profile`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ profile_id: profileId, confirm: true }),
        signal: AbortSignal.timeout(60_000),
      });
      if (!res.ok) {
        return { success: false, error: await res.text() };
      }
      return { success: true };
    }
  );

  ipcMain.handle(
    "luminara:diagnostics-reset-all",
    async (_e, phrase: string) => {
      if (phrase !== "RESET LUMINARA") {
        return { success: false, error: "Confirmation phrase did not match" };
      }
      await backend.shutdown();
      const home = getLuminaraHome();
      fs.rmSync(home, { recursive: true, force: true });
      return { success: true, message: "Luminara home cleared. Restart the app." };
    }
  );
}
