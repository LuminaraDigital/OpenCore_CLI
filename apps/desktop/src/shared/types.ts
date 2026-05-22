/** Shared types between main, preload, and renderer. */

export type SetupState = {
  ollamaInstalled: boolean;
  modelInstalled: boolean;
  profileCreated: boolean;
  connectorsSetup: boolean;
  setupComplete: boolean;
  completionPercent?: number;
  error?: string;
};

export type BackendStatus = {
  running: boolean;
  healthy: boolean;
  port: number;
  url: string;
  retries: number;
  lastError?: string;
};

export type OllamaStatus = {
  installed: boolean;
  running: boolean;
  models: string[];
  luminaraBrainInstalled: boolean;
  luminaraBrainModel?: string;
  baseUrl: string;
  error?: string;
};

export type SystemInfo = {
  version: string;
  platform: NodeJS.Platform;
  arch: string;
  luminaraHome: string;
};

export type SystemSpecs = {
  platform: NodeJS.Platform;
  windowsBuild: string;
  ramGb: number;
  freeDiskGb: number | null;
  isWindows10Plus: boolean;
};

export type UpdateInfo = {
  version: string;
  releaseNotes?: string;
};

export type LuminaraBrainTier = "fast" | "balanced" | "best";

export type InferenceBackendInfo = {
  name: "ollama" | "atomic-chat" | "none";
  url: string;
  modelsAvailable: string[];
  hasLuminaraBrain: boolean;
  version?: string;
};

export type LuminaraPersistedState = {
  setupComplete: boolean;
  firstRunComplete: boolean;
  inferenceBackend: "ollama" | "atomic-chat" | null;
  inferenceUrl: string | null;
  modelInstalled: boolean;
  startupRegistered: boolean;
};

export interface LuminaraAPI {
  system: {
    getVersion(): Promise<string>;
    getPlatform(): Promise<NodeJS.Platform>;
    getSpecs(): Promise<SystemSpecs>;
    openExternal(url: string): Promise<void>;
    showSaveDialog(options?: {
      title?: string;
      defaultPath?: string;
      filters?: { name: string; extensions: string[] }[];
    }): Promise<string | undefined>;
  };
  inference: {
    detect(): Promise<InferenceBackendInfo>;
    getActive(): Promise<InferenceBackendInfo>;
  };
  state: {
    get(): Promise<LuminaraPersistedState>;
    isFirstRun(): Promise<boolean>;
    markComplete(): Promise<void>;
    reset(): Promise<void>;
  };
  startup: {
    isRegistered(): Promise<boolean>;
    enable(): Promise<boolean>;
    disable(): Promise<boolean>;
  };
  tray: {
    setIcon(state: "idle" | "active" | "alert" | "error"): Promise<void>;
  };
  setup: {
    getSetupState(): Promise<SetupState>;
    runBootstrap(): Promise<SetupState>;
    installOllama(): Promise<{
      opened: boolean;
      installed?: boolean;
      url: string;
      error?: string;
    }>;
    pullModel(tier: LuminaraBrainTier): Promise<{ success: boolean; model?: string; error?: string }>;
  };
  backend: {
    getStatus(): Promise<BackendStatus>;
    restart(): Promise<BackendStatus>;
  };
  ollama: {
    getStatus(): Promise<OllamaStatus>;
    listModels(): Promise<string[]>;
    checkLuminaraBrain(): Promise<{
      installed: boolean;
      model?: string;
    }>;
  };
  updates: {
    onUpdateAvailable(
      callback: (info: UpdateInfo) => void
    ): () => void;
    onUpdateReady(callback: (info: UpdateInfo) => void): () => void;
    installUpdate(): Promise<void>;
    checkForUpdates(): Promise<void>;
  };
  logs: {
    openLogsFolder(): Promise<void>;
    exportDiagnostics(): Promise<{ savedTo?: string; error?: string }>;
  };
  window: {
    minimize(): void;
    maximize(): void;
    close(): void;
  };
  oauth: {
    startFlow(args: {
      authUrl: string;
      redirectUri: string;
      connector?: string;
    }): Promise<
      | { success: false }
      | { success: true; code: string; state: string; connector?: string }
    >;
    onCallback(
      callback: (payload: { code: string; state: string; connector?: string }) => void
    ): () => void;
  };
  auth: {
    login(email: string, password: string): Promise<{
      success: boolean;
      token?: string;
      session?: {
        client_id: string;
        email: string;
        profile_id: string;
        business_name: string;
        tier?: string;
        founding_client?: boolean;
      };
      error?: string;
    }>;
    logout(): Promise<void>;
    isLoggedIn(): Promise<boolean>;
    getSession(): Promise<{
      token: string;
      profileId: string;
      businessName: string;
      email: string;
    } | null>;
    saveSession(session: {
      token: string;
      profileId: string;
      businessName: string;
      email: string;
    }): Promise<void>;
  };
  secrets: {
    list(): Promise<
      Array<{
        id: string;
        label: string;
        envVar: string;
        description: string;
        category: string;
        isSet: boolean;
        masked?: string;
      }>
    >;
    set(envVar: string, value: string): Promise<{ ok: boolean }>;
    delete(envVar: string): Promise<{ ok: boolean }>;
    syncEnv(): Promise<{ ok: boolean }>;
    importGoogleOAuthJson(): Promise<{ ok: boolean; error?: string }>;
  };
  diagnostics: {
    collect(): Promise<Record<string, unknown>>;
    exportReport(report: Record<string, unknown>): Promise<{ savedTo?: string; error?: string }>;
    repairRuntime(): Promise<Record<string, unknown>>;
    pullModel(tier?: LuminaraBrainTier): Promise<{ success: boolean; model?: string; error?: string }>;
    rebuildMemory(profileId: string): Promise<{ success: boolean; error?: string; detail?: unknown }>;
    resetProfile(profileId: string): Promise<{ success: boolean; error?: string }>;
    resetAll(phrase: string): Promise<{ success: boolean; error?: string; message?: string }>;
  };
}

declare global {
  interface Window {
    luminara: LuminaraAPI;
  }
}

export {};
