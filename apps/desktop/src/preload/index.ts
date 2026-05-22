/**
 * Secure preload bridge — exposes `window.luminara` to the renderer.
 */

import { contextBridge, ipcRenderer } from "electron";

import type { LuminaraAPI, LuminaraBrainTier, UpdateInfo } from "../shared/types.js";

function subscribe<T>(channel: string, callback: (payload: T) => void): () => void {
  const handler = (_event: unknown, payload: T) => callback(payload);
  ipcRenderer.on(channel, handler);
  return () => ipcRenderer.removeListener(channel, handler);
}

const luminara: LuminaraAPI = {
  inference: {
    detect: () => ipcRenderer.invoke("luminara:inference-detect"),
    getActive: () => ipcRenderer.invoke("luminara:inference-get-active"),
  },
  state: {
    get: () => ipcRenderer.invoke("luminara:state-get"),
    isFirstRun: () => ipcRenderer.invoke("luminara:is-first-run"),
    markComplete: () => ipcRenderer.invoke("luminara:mark-setup-complete"),
    reset: () => ipcRenderer.invoke("luminara:reset-setup"),
  },
  startup: {
    isRegistered: () => ipcRenderer.invoke("luminara:startup-is-registered"),
    enable: () => ipcRenderer.invoke("luminara:startup-enable"),
    disable: () => ipcRenderer.invoke("luminara:startup-disable"),
  },
  tray: {
    setIcon: (state) => ipcRenderer.invoke("luminara:tray-set-icon", state),
  },
  system: {
    getVersion: () => ipcRenderer.invoke("luminara:system-version"),
    getPlatform: () => ipcRenderer.invoke("luminara:system-platform"),
    getSpecs: () => ipcRenderer.invoke("luminara:system-specs"),
    openExternal: (url: string) =>
      ipcRenderer.invoke("luminara:system-open-external", url),
    showSaveDialog: (options) =>
      ipcRenderer.invoke("luminara:system-save-dialog", options ?? {}),
  },
  setup: {
    getSetupState: () => ipcRenderer.invoke("luminara:setup-get-state"),
    runBootstrap: () => ipcRenderer.invoke("luminara:setup-run-bootstrap"),
    installOllama: () => ipcRenderer.invoke("luminara:setup-install-ollama"),
    pullModel: (tier: LuminaraBrainTier) =>
      ipcRenderer.invoke("luminara:setup-pull-model", tier),
  },
  backend: {
    getStatus: () => ipcRenderer.invoke("luminara:backend-status"),
    restart: () => ipcRenderer.invoke("luminara:backend-restart"),
  },
  ollama: {
    getStatus: () => ipcRenderer.invoke("luminara:ollama-status"),
    listModels: () => ipcRenderer.invoke("luminara:ollama-list-models"),
    checkLuminaraBrain: () => ipcRenderer.invoke("luminara:ollama-check-brain"),
  },
  updates: {
    onUpdateAvailable: (callback) =>
      subscribe<UpdateInfo>("luminara:update-available", callback),
    onUpdateReady: (callback) =>
      subscribe<UpdateInfo>("luminara:update-ready", callback),
    installUpdate: () => ipcRenderer.invoke("luminara:updates-install"),
    checkForUpdates: () => ipcRenderer.invoke("luminara:updates-check"),
  },
  logs: {
    openLogsFolder: () => ipcRenderer.invoke("luminara:logs-open-folder"),
    exportDiagnostics: () =>
      ipcRenderer.invoke("luminara:logs-export-diagnostics"),
  },
  window: {
    minimize: () => ipcRenderer.send("luminara:window-minimize"),
    maximize: () => ipcRenderer.send("luminara:window-maximize"),
    close: () => ipcRenderer.send("luminara:window-close"),
  },
  oauth: {
    startFlow: (args) => ipcRenderer.invoke("luminara:oauth-start", args),
    onCallback: (callback) =>
      subscribe<{ code: string; state: string; connector?: string }>(
        "luminara:oauth-callback",
        callback
      ),
  },
  auth: {
    login: async (email: string, password: string) => {
      const res = await fetch("http://127.0.0.1:8742/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const data = (await res.json()) as {
        success?: boolean;
        token?: string;
        session?: {
          client_id: string;
          email: string;
          profile_id: string;
          business_name: string;
        };
        detail?: string;
      };
      if (!res.ok || !data.token || !data.session) {
        return { success: false, error: data.detail ?? "Login failed" };
      }
      await ipcRenderer.invoke("luminara:auth-save-session", {
        token: data.token,
        profileId: data.session.profile_id,
        businessName: data.session.business_name,
        email: data.session.email,
      });
      return { success: true, token: data.token, session: data.session };
    },
    logout: async () => {
      await ipcRenderer.invoke("luminara:auth-clear-session");
      try {
        await fetch("http://127.0.0.1:8742/auth/logout", { method: "POST" });
      } catch {
        /* offline ok */
      }
    },
    isLoggedIn: () => ipcRenderer.invoke("luminara:auth-is-logged-in"),
    getSession: () => ipcRenderer.invoke("luminara:auth-get-session"),
    saveSession: (session: {
      token: string;
      profileId: string;
      businessName: string;
      email: string;
    }) => ipcRenderer.invoke("luminara:auth-save-session", session),
  },
  secrets: {
    list: () => ipcRenderer.invoke("luminara:secrets-list"),
    set: (envVar: string, value: string) =>
      ipcRenderer.invoke("luminara:secrets-set", envVar, value),
    delete: (envVar: string) => ipcRenderer.invoke("luminara:secrets-delete", envVar),
    syncEnv: () => ipcRenderer.invoke("luminara:secrets-sync-env"),
    importGoogleOAuthJson: () =>
      ipcRenderer.invoke("luminara:secrets-import-google-oauth"),
  },
  diagnostics: {
    collect: () => ipcRenderer.invoke("luminara:diagnostics-collect"),
    exportReport: (report) => ipcRenderer.invoke("luminara:diagnostics-export", report),
    repairRuntime: () => ipcRenderer.invoke("luminara:repair-runtime"),
    pullModel: (tier) => ipcRenderer.invoke("luminara:repair-pull-model", tier),
    rebuildMemory: (profileId) =>
      ipcRenderer.invoke("luminara:diagnostics-rebuild-memory", profileId),
    resetProfile: (profileId) =>
      ipcRenderer.invoke("luminara:diagnostics-reset-profile", profileId),
    resetAll: (phrase) => ipcRenderer.invoke("luminara:diagnostics-reset-all", phrase),
  },
};

contextBridge.exposeInMainWorld("luminara", luminara);
