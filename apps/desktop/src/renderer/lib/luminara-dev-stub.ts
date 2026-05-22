/**
 * Browser-only dev fallback when Electron preload is absent (Vite at :5173).
 * Enables UI/API testing without window.luminara IPC.
 */
import type { LuminaraAPI } from "../../shared/types";

const noop = () => () => {};

const defaultSetup = {
  setupComplete: true,
  ollamaInstalled: true,
  modelInstalled: true,
  profileCreated: true,
  connectorsSetup: false,
  completionPercent: 50,
};

export function installLuminaraDevStub(): void {
  if (typeof window === "undefined" || window.luminara) return;

  const stub = {
    system: {
      getVersion: async () => "1.0.0-dev",
      getPlatform: async () => "win32",
      getSpecs: async () => ({
        ramGb: 16,
        cpuCores: 8,
        diskFreeGb: 100,
        gpu: "dev-stub",
      }),
      openExternal: async (url: string) => {
        window.open(url, "_blank", "noopener,noreferrer");
      },
    },
    updates: {
      onUpdateAvailable: noop,
      onUpdateReady: noop,
      installUpdate: async () => {},
      checkForUpdates: async () => {},
    },
    secrets: {
      list: async () => [],
      set: async () => ({ ok: true }),
      delete: async () => ({ ok: true }),
      syncEnv: async () => ({ ok: true }),
      importGoogleOAuthJson: async () => ({
        ok: false,
        error: "Import OAuth JSON requires the Luminara desktop app (Electron).",
      }),
    },
    setup: {
      getSetupState: async () => defaultSetup,
      runBootstrap: async () => defaultSetup,
      installOllama: async () => ({
        opened: false,
        url: "https://ollama.com/download",
        error: "Use Electron app for bundled installer",
      }),
      pullModel: async () => ({ success: false }),
    },
    backend: {
      getStatus: async () => ({
        running: true,
        healthy: true,
        port: 8742,
        url: "http://127.0.0.1:8742",
        retries: 0,
      }),
      restart: async () => ({
        running: true,
        healthy: true,
        port: 8742,
        url: "http://127.0.0.1:8742",
        retries: 0,
      }),
    },
    oauth: {
      startFlow: async () => ({
        success: false as const,
        reason: "cancelled" as const,
      }),
      onCallback: noop,
    },
    inference: {
      detect: async () => ({ backend: "ollama", label: "Ollama (dev)" }),
      getActive: async () => ({ backend: "ollama", label: "Ollama (dev)" }),
    },
    ollama: {
      getStatus: async () => ({ running: true, installed: true }),
      listModels: async () => [],
      checkLuminaraBrain: async () => ({ installed: false }),
    },
    auth: {
      login: async () => ({ success: false, error: "Auth requires Electron" }),
      logout: async () => {},
      isLoggedIn: async () => false,
      getSession: async () => null,
      saveSession: async () => {},
    },
    startup: {
      isRegistered: async () => false,
      enable: async () => false,
      disable: async () => true,
    },
    logs: { openLogsFolder: async () => {}, exportDiagnostics: async () => ({}) },
    window: { minimize: () => {}, maximize: () => {}, close: () => {} },
    state: {
      get: async () => ({}),
      isFirstRun: async () => false,
      markComplete: async () => {},
      reset: async () => {},
    },
    tray: { setIcon: async () => {} },
    diagnostics: {
      collect: async () => ({}),
      exportReport: async () => ({}),
      repairRuntime: async () => ({ success: false }),
      pullModel: async () => ({ success: false }),
      rebuildMemory: async () => ({ success: false }),
      resetProfile: async () => ({ success: false }),
      resetAll: async () => ({ success: false }),
    },
    training: {
      getStatus: async () => ({}),
      start: async () => ({ success: false }),
      stop: async () => ({ success: false }),
    },
  } as unknown as LuminaraAPI;

  (window as Window & { luminara: LuminaraAPI }).luminara = stub;
  console.info("[luminara] Dev IPC stub active — use Electron for OAuth and secrets import.");
}
