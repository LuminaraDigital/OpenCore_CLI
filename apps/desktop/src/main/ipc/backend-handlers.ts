import { app, dialog, ipcMain, shell, BrowserWindow } from "electron";

import type { BackendManager } from "../backend.js";
import type { OllamaManager } from "../ollama.js";
import { getLuminaraHome } from "../paths.js";

export function registerBackendHandlers(
  backend: BackendManager,
  ollama: OllamaManager
): void {
  ipcMain.handle("luminara:backend-status", async () => {
    const healthy = await backend.pingHealth();
    return backend.getStatus(healthy);
  });

  ipcMain.handle("luminara:backend-restart", () => backend.restart());

  ipcMain.handle("luminara:system-version", () => app.getVersion());

  ipcMain.handle("luminara:system-platform", () => process.platform);

  ipcMain.handle("luminara:system-open-external", async (_e, url: string) => {
    await shell.openExternal(url);
  });

  ipcMain.handle(
    "luminara:system-save-dialog",
    async (_e, options: Electron.SaveDialogOptions) => {
      const win = BrowserWindow.getFocusedWindow();
      const result = win
        ? await dialog.showSaveDialog(win, options)
        : await dialog.showSaveDialog(options);
      return result.canceled ? undefined : result.filePath;
    }
  );

  ipcMain.handle("luminara:ollama-status", () => ollama.getStatus());

  ipcMain.handle("luminara:ollama-list-models", () => ollama.listModels());

  ipcMain.handle("luminara:ollama-check-brain", () => ollama.checkLuminaraBrain());

  ipcMain.handle("luminara:logs-open-folder", async () => {
    const home = getLuminaraHome();
    const logs = `${home}/logs`;
    await shell.openPath(logs);
  });

  ipcMain.handle("luminara:logs-export-diagnostics", async () => {
    const status = await backend.pingHealth();
    if (!status) {
      return { error: "Backend is not reachable" };
    }
    try {
      const res = await fetch(
        `${backend.getUrl()}/diagnostics/export-logs`,
        { signal: AbortSignal.timeout(60_000) }
      );
      if (!res.ok) {
        return { error: `Export failed: ${res.status}` };
      }
      const buf = Buffer.from(await res.arrayBuffer());
      const win = BrowserWindow.getFocusedWindow();
      const save = win
        ? await dialog.showSaveDialog(win, {
            title: "Save diagnostics bundle",
            defaultPath: `luminara-diagnostics-${Date.now()}.zip`,
            filters: [{ name: "ZIP", extensions: ["zip"] }],
          })
        : await dialog.showSaveDialog({
            title: "Save diagnostics bundle",
            defaultPath: `luminara-diagnostics-${Date.now()}.zip`,
            filters: [{ name: "ZIP", extensions: ["zip"] }],
          });
      if (save.canceled || !save.filePath) {
        return { error: "Save cancelled" };
      }
      const fs = await import("node:fs/promises");
      await fs.writeFile(save.filePath, buf);
      return { savedTo: save.filePath };
    } catch (err) {
      return {
        error: err instanceof Error ? err.message : String(err),
      };
    }
  });
}
