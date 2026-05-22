/**
 * electron-updater — checks on startup + every 4h; installs on graceful quit.
 */

import { app, BrowserWindow, ipcMain } from "electron";
import electronUpdater from "electron-updater";

const { autoUpdater } = electronUpdater;

import type { UpdateInfo } from "../shared/types.js";
import { logAudit } from "./audit.js";

const CHECK_INTERVAL_MS = 4 * 60 * 60 * 1000;

export class UpdaterManager {
  private checkTimer: NodeJS.Timeout | null = null;
  private updateReady = false;
  private pendingVersion: string | undefined;

  start(mainWindow: () => BrowserWindow | null): void {
    autoUpdater.autoDownload = true;
    autoUpdater.autoInstallOnAppQuit = true;

    autoUpdater.on("checking-for-update", () => {
      logAudit("UPDATE_CHECK", "Checking for updates");
    });

    autoUpdater.on("update-not-available", () => {
      logAudit("UPDATE_NONE", "No update available", "ok");
    });

    autoUpdater.on("update-available", (info) => {
      logAudit("UPDATE_AVAILABLE", `Version ${info.version} available`);
      this.broadcast(mainWindow, "luminara:update-available", {
        version: info.version,
        releaseNotes:
          typeof info.releaseNotes === "string"
            ? info.releaseNotes
            : undefined,
      });
    });

    autoUpdater.on("update-downloaded", (info) => {
      this.updateReady = true;
      this.pendingVersion = info.version;
      logAudit("UPDATE_READY", `Version ${info.version} downloaded; install on quit`);
      this.broadcast(mainWindow, "luminara:update-ready", {
        version: info.version,
      });
    });

    autoUpdater.on("error", (err) => {
      logAudit("UPDATE_ERROR", err.message, "error");
      console.warn("[updater]", err.message);
    });

    app.on("before-quit", () => {
      if (this.updateReady) {
        logAudit(
          "UPDATE_INSTALL",
          `Installing ${this.pendingVersion ?? "update"} on quit`
        );
      }
    });

    void this.checkForUpdates();

    this.checkTimer = setInterval(() => {
      void this.checkForUpdates();
    }, CHECK_INTERVAL_MS);
  }

  stop(): void {
    if (this.checkTimer) {
      clearInterval(this.checkTimer);
      this.checkTimer = null;
    }
  }

  async checkForUpdates(): Promise<void> {
    if (!app.isPackaged && !process.env.FORCE_UPDATER_CHECK) {
      return;
    }
    try {
      await autoUpdater.checkForUpdates();
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      logAudit("UPDATE_CHECK_FAILED", message, "error");
      console.warn("[updater] check failed", err);
    }
  }

  /** User chose “Restart to install” — graceful quit triggers autoInstallOnAppQuit. */
  restartToInstall(): void {
    if (!this.updateReady) return;
    logAudit("UPDATE_RESTART_REQUESTED", `User restart for ${this.pendingVersion}`);
    app.quit();
  }

  isUpdateReady(): boolean {
    return this.updateReady;
  }

  private broadcast(
    getWindow: () => BrowserWindow | null,
    channel: string,
    payload: UpdateInfo
  ): void {
    const win = getWindow();
    win?.webContents.send(channel, payload);
  }
}

export function registerUpdaterIpc(updater: UpdaterManager): void {
  ipcMain.handle("luminara:updates-check", () => updater.checkForUpdates());
  ipcMain.handle("luminara:updates-install", () => {
    updater.restartToInstall();
  });
}
