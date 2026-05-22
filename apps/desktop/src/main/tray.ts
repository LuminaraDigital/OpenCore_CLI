/**
 * System tray — hide-on-close, dispatcher controls, status icon polling.
 */

import {
  app,
  Menu,
  Tray,
  nativeImage,
  Notification,
  type BrowserWindow,
} from "electron";
import fs from "node:fs";
import path from "node:path";

import { getRepoRoot } from "./paths.js";
import {
  loadLuminaraState,
  saveLuminaraState,
} from "./luminara_state.js";

export type TrayIconState = "idle" | "active" | "alert" | "error";

let tray: Tray | null = null;
let pollTimer: NodeJS.Timeout | null = null;
let mainWindowRef: (() => BrowserWindow | null) | null = null;
let backendUrlRef: (() => string) | null = null;
let onCheckUpdates: (() => void) | null = null;
let onQuit: (() => Promise<void>) | null = null;
let isQuitting = false;

const ICON_FILES: Record<TrayIconState, string> = {
  idle: "tray-icon.png",
  active: "tray-icon-active.png",
  alert: "tray-icon-alert.png",
  error: "tray-icon-error.png",
};

function iconPath(state: TrayIconState): string {
  const root = getRepoRoot();
  const named = path.join(root, "build-resources", "icons", ICON_FILES[state]);
  const fallback = path.join(root, "build-resources", "icons", "icon.png");
  if (fs.existsSync(named)) return named;
  return fallback;
}

function loadTrayImage(state: TrayIconState) {
  const img = nativeImage.createFromPath(iconPath(state));
  if (img.isEmpty()) return img;
  return img.resize({ width: 16, height: 16 });
}

export function setTrayQuitting(quitting: boolean): void {
  isQuitting = quitting;
}

export function createTray(
  getWindow: () => BrowserWindow | null,
  options: {
    getBackendUrl: () => string;
    onCheckUpdates: () => void;
    onQuit: () => Promise<void>;
  }
): Tray {
  mainWindowRef = getWindow;
  backendUrlRef = options.getBackendUrl;
  onCheckUpdates = options.onCheckUpdates;
  onQuit = options.onQuit;

  tray = new Tray(loadTrayImage("idle"));
  tray.setToolTip("Luminara — Your AI Marketing Team");
  rebuildMenu();

  tray.on("click", () => {
    const win = mainWindowRef?.();
    if (!win) return;
    if (win.isVisible()) {
      win.hide();
    } else {
      win.show();
      win.focus();
    }
  });

  if (!pollTimer) {
    pollTimer = setInterval(() => void refreshTrayState(), 30_000);
    void refreshTrayState();
  }

  return tray;
}

export function updateTrayIcon(state: TrayIconState): void {
  if (!tray) return;
  tray.setImage(loadTrayImage(state));
}

export function destroyTray(): void {
  if (pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
  tray?.destroy();
  tray = null;
}

export function notifyHideToTrayOnce(): void {
  const state = loadLuminaraState();
  if (state.hideToTrayNoticeShown) return;
  saveLuminaraState({ hideToTrayNoticeShown: true });
  if (Notification.isSupported()) {
    new Notification({
      title: "Luminara",
      body: "Luminara is still running in the background. Your AI team keeps working.",
    }).show();
  }
}

async function refreshTrayState(): Promise<void> {
  const url = backendUrlRef?.() ?? "http://127.0.0.1:8742";
  try {
    const health = await fetch(`${url}/health`, { signal: AbortSignal.timeout(3000) });
    if (!health.ok) {
      updateTrayIcon("error");
      return;
    }

    const [dispatcherRes, approvalsRes] = await Promise.all([
      fetch(`${url}/kanban/dispatcher/status`, { signal: AbortSignal.timeout(3000) }),
      fetch(`${url}/approvals`, { signal: AbortSignal.timeout(3000) }),
    ]);

    let pending = 0;
    if (approvalsRes.ok) {
      const data = (await approvalsRes.json()) as { items?: unknown[] } | unknown[];
      pending = Array.isArray(data)
        ? data.length
        : Array.isArray(data.items)
          ? data.items.length
          : 0;
    }

    if (pending > 0) {
      updateTrayIcon("alert");
      return;
    }

    if (dispatcherRes.ok) {
      const d = (await dispatcherRes.json()) as { running?: boolean; active_workers?: number };
      if (d.running || (d.active_workers ?? 0) > 0) {
        updateTrayIcon("active");
        return;
      }
    }

    updateTrayIcon("idle");
  } catch {
    updateTrayIcon("error");
  }
}

function rebuildMenu(): void {
  if (!tray) return;

  const menu = Menu.buildFromTemplate([
    { label: `Luminara v${app.getVersion()}`, enabled: false },
    { type: "separator" },
    {
      label: "Open Dashboard",
      click: () => {
        const win = mainWindowRef?.();
        if (!win) return;
        win.show();
        win.focus();
        void win.webContents.executeJavaScript(
          `window.location.hash = '#/dashboard'`
        );
      },
    },
    {
      label: "Agent Status",
      click: () => void showAgentStatusNotification(),
    },
    { type: "separator" },
    {
      label: "Pause All Agents",
      click: () => void postDispatcher("/kanban/dispatcher/stop"),
    },
    {
      label: "Resume Agents",
      click: () => void postDispatcher("/kanban/dispatcher/start"),
    },
    { type: "separator" },
    {
      label: "Check for Updates",
      click: () => onCheckUpdates?.(),
    },
    {
      label: "Settings",
      click: () => {
        const win = mainWindowRef?.();
        if (!win) return;
        win.show();
        win.focus();
        void win.webContents.executeJavaScript(
          `window.location.hash = '#/settings'`
        );
      },
    },
    { type: "separator" },
    {
      label: "Quit Luminara",
      click: () => {
        setTrayQuitting(true);
        void onQuit?.();
      },
    },
  ]);

  tray.setContextMenu(menu);
}

async function postDispatcher(pathSuffix: string): Promise<void> {
  const url = backendUrlRef?.() ?? "http://127.0.0.1:8742";
  try {
    await fetch(`${url}${pathSuffix}`, { method: "POST" });
    await refreshTrayState();
    rebuildMenu();
  } catch (err) {
    console.warn("[tray] dispatcher request failed", err);
  }
}

async function showAgentStatusNotification(): Promise<void> {
  const url = backendUrlRef?.() ?? "http://127.0.0.1:8742";
  try {
    const res = await fetch(`${url}/kanban/dispatcher/status`, {
      signal: AbortSignal.timeout(5000),
    });
    const data = res.ok
      ? ((await res.json()) as { running?: boolean; active_workers?: number })
      : {};
    const workers = data.active_workers ?? 0;
    const running = data.running ? "running" : "stopped";
    if (Notification.isSupported()) {
      new Notification({
        title: "Luminara agents",
        body: `Dispatcher is ${running}. Active workers: ${workers}.`,
      }).show();
    }
  } catch {
    if (Notification.isSupported()) {
      new Notification({
        title: "Luminara agents",
        body: "Could not reach the local backend.",
      }).show();
    }
  }
}
