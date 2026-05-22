/**
 * Luminara Desktop — main process entry.
 */

import {
  app,
  BrowserWindow,
  Menu,
  Notification,
  nativeImage,
  shell,
} from "electron";
import path from "node:path";

import { BackendManager } from "./backend.js";
import { registerBackendHandlers } from "./ipc/backend-handlers.js";
import { registerDiagnosticsHandlers } from "./ipc/diagnostics-handlers.js";
import { registerInferenceHandlers } from "./ipc/inference-handlers.js";
import { registerLuminaraStateHandlers } from "./ipc/luminara-state-handlers.js";
import { registerSetupHandlers } from "./ipc/setup-handlers.js";
import { registerStartupHandlers } from "./ipc/startup-handlers.js";
import { registerSystemHandlers } from "./ipc/system-handlers.js";
import { registerTrayHandlers } from "./ipc/tray-handlers.js";
import { registerAuthHandlers } from "./ipc/auth-handlers.js";
import { registerSecretsHandlers } from "./ipc/secrets-handlers.js";
import { registerWindowHandlers } from "./ipc/window-handlers.js";
import { getOrCreateJwtSecret } from "./auth/jwt-secret.js";
import { registerOAuthHandlers } from "./oauth.js";
import { detectInferenceBackend } from "./inference_detector.js";
import {
  isFirstRun,
  saveLuminaraState,
} from "./luminara_state.js";
import { OllamaManager } from "./ollama.js";
import {
  getIconPath,
  getPreloadPath,
  getRendererUrl,
} from "./paths.js";
import { SetupManager } from "./setup.js";
import {
  isRegisteredForStartup,
  isStartupLaunch,
  registerStartupLaunch,
} from "./startup.js";
import {
  createTray,
  destroyTray,
  notifyHideToTrayOnce,
  setTrayQuitting,
  updateTrayIcon,
} from "./tray.js";
import {
  registerUpdaterIpc,
  UpdaterManager,
} from "./updater.js";

const isDev = !app.isPackaged;
const MIN_WIDTH = 1280;
const MIN_HEIGHT = 800;
const bootStartup = isStartupLaunch();

let mainWindow: BrowserWindow | null = null;
let allowQuit = false;
const backend = new BackendManager();
const ollama = new OllamaManager();
const setup = new SetupManager(backend, ollama);
const updater = new UpdaterManager();

export async function createMainWindow(): Promise<BrowserWindow> {
  const iconPath = getIconPath();
  const icon = nativeImage.createFromPath(iconPath);

  mainWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    minWidth: MIN_WIDTH,
    minHeight: MIN_HEIGHT,
    title: "Luminara Digital",
    show: false,
    backgroundColor: "#0d0d0d",
    icon: icon.isEmpty() ? undefined : icon,
    webPreferences: {
      preload: getPreloadPath(),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false,
      webSecurity: true,
    },
  });

  mainWindow.webContents.on(
    "did-fail-load",
    (_event, errorCode, errorDescription, validatedURL) => {
      console.error(
        `[renderer] did-fail-load ${errorCode} ${errorDescription} ${validatedURL}`
      );
    }
  );
  mainWindow.webContents.on("render-process-gone", (_event, details) => {
    console.error("[renderer] render-process-gone", details);
  });
  mainWindow.webContents.on(
    "console-message",
    (_event, level, message, line, sourceId) => {
      if (level >= 2) {
        console.warn(`[renderer] ${message} (${sourceId}:${line})`);
      }
    }
  );

  mainWindow.on("close", (event) => {
    if (allowQuit) return;
    event.preventDefault();
    mainWindow?.hide();
    notifyHideToTrayOnce();
  });

  const target = getRendererUrl(isDev);
  if (isDev) {
    await mainWindow.loadURL(target);
    mainWindow.webContents.openDevTools({ mode: "right" });
  } else {
    await mainWindow.loadFile(target);
  }

  mainWindow.webContents.once("did-finish-load", () => {
    if (!mainWindow?.isVisible()) {
      mainWindow?.show();
    }
  });

  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    void shell.openExternal(url);
    return { action: "deny" };
  });

  return mainWindow;
}

export function getMainWindow(): BrowserWindow | null {
  return mainWindow;
}

function handleDeepLink(url: string): void {
  if (!url.startsWith("luminara://")) return;
  mainWindow?.webContents.send("luminara:deep-link", url);
}

async function showInitialWindow(): Promise<void> {
  if (!mainWindow) return;

  if (bootStartup && !isFirstRun()) {
    updateTrayIcon("idle");
    return;
  }

  const show = () => {
    if (!mainWindow?.isVisible()) {
      mainWindow?.show();
      mainWindow?.focus();
    }
  };
  mainWindow.once("ready-to-show", show);
  show();
}

export async function startApp(): Promise<void> {
  if (!app.requestSingleInstanceLock()) {
    app.quit();
    return;
  }

  app.on("second-instance", (_event, argv) => {
    const link = argv.find((a) => a.startsWith("luminara://"));
    if (link) handleDeepLink(link);
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.show();
      mainWindow.focus();
    }
  });

  await app.whenReady();

  if (process.platform === "darwin") {
    const icon = nativeImage.createFromPath(getIconPath());
    if (!icon.isEmpty()) {
      app.dock?.setIcon(icon);
    }
  }

  if (process.defaultApp) {
    if (process.argv.length >= 2) {
      app.setAsDefaultProtocolClient("luminara", process.execPath, [
        path.resolve(process.argv[1]),
      ]);
    }
  } else {
    app.setAsDefaultProtocolClient("luminara");
  }

  registerAuthHandlers(getOrCreateJwtSecret);
  registerSecretsHandlers();
  registerSetupHandlers(setup, ollama, backend);
  registerBackendHandlers(backend, ollama);
  registerDiagnosticsHandlers(backend, ollama);
  registerSystemHandlers();
  registerWindowHandlers(getMainWindow);
  registerOAuthHandlers(getMainWindow);
  registerUpdaterIpc(updater);
  registerInferenceHandlers();
  registerStartupHandlers();
  registerLuminaraStateHandlers();
  registerTrayHandlers();

  saveLuminaraState({});

  await createMainWindow();

  createTray(getMainWindow, {
    getBackendUrl: () => backend.getUrl(),
    onCheckUpdates: () => void updater.checkForUpdates(),
    onQuit: async () => {
      allowQuit = true;
      setTrayQuitting(true);
      updater.stop();
      destroyTray();
      await backend.shutdown();
      app.quit();
    },
  });

  const backendStatus = await backend.start();
  if (!backendStatus.healthy) {
    updateTrayIcon("error");
    mainWindow?.webContents.send("luminara:backend-unhealthy", backendStatus);
  }

  const inference = await detectInferenceBackend();
  saveLuminaraState({
    inferenceBackend: inference.name === "none" ? null : inference.name,
    inferenceUrl: inference.url || null,
    modelInstalled: inference.hasLuminaraBrain,
    ollamaInstalled: inference.name === "ollama",
  });

  if (!isRegisteredForStartup() && app.isPackaged) {
    registerStartupLaunch();
    saveLuminaraState({ startupRegistered: true });
  }

  updater.start(getMainWindow);

  await showInitialWindow();

  if (isFirstRun() && !bootStartup) {
    void setup.runBootstrap().then((state) => {
      mainWindow?.webContents.send("luminara:setup-complete", state);
    });
  }

  if (bootStartup && !isFirstRun()) {
    try {
      const res = await fetch(`${backend.getUrl()}/approvals`, {
        signal: AbortSignal.timeout(5000),
      });
      if (res.ok) {
        const data = (await res.json()) as unknown[] | { items?: unknown[] };
        const count = Array.isArray(data)
          ? data.length
          : Array.isArray(data.items)
            ? data.items.length
            : 0;
        if (count > 0 && Notification.isSupported()) {
          new Notification({
            title: "Luminara Digital",
            body: `You have ${count} approval${count === 1 ? "" : "s"} waiting for review.`,
          }).show();
        }
      }
    } catch {
      /* optional boot notification */
    }
  }

  app.on("activate", async () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      await createMainWindow();
      mainWindow?.show();
    } else {
      mainWindow?.show();
    }
  });

  app.on("open-url", (event, url) => {
    event.preventDefault();
    handleDeepLink(url);
  });

  app.on("window-all-closed", () => {
    if (process.platform !== "darwin") {
      /* keep running in tray */
    }
  });

  let shuttingDown = false;
  app.on("before-quit", (event) => {
    if (!allowQuit) {
      event.preventDefault();
      mainWindow?.hide();
      notifyHideToTrayOnce();
      return;
    }
    if (shuttingDown) return;
    event.preventDefault();
    shuttingDown = true;
    updater.stop();
    destroyTray();
    void backend.shutdown().finally(() => app.quit());
  });

  if (isDev) {
    Menu.setApplicationMenu(null);
  }
}
