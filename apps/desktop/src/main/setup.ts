/**
 * First-run bootstrap orchestration.
 */

import fs from "node:fs";
import path from "node:path";

import type { SetupState } from "../shared/types.js";
import type { BackendManager } from "./backend.js";
import { markSetupComplete } from "./luminara_state.js";
import { getAppStatePath, getLuminaraHome } from "./paths.js";
import type { OllamaManager } from "./ollama.js";

type AppStateFile = SetupState & {
  version?: number;
  completedAt?: string;
};

export class SetupManager {
  constructor(
    private backend: BackendManager,
    private ollama: OllamaManager
  ) {}

  isFirstRun(): boolean {
    const state = this.readState();
    return !state?.setupComplete;
  }

  readState(): AppStateFile | null {
    const file = getAppStatePath();
    if (!fs.existsSync(file)) return null;
    try {
      return JSON.parse(fs.readFileSync(file, "utf-8")) as AppStateFile;
    } catch {
      return null;
    }
  }

  async getSetupState(): Promise<SetupState> {
    const saved = this.readState();
    const ollamaStatus = await this.ollama.getStatus();
    const brain = await this.ollama.checkLuminaraBrain();

    let profileCreated = saved?.profileCreated ?? false;
    let connectorsSetup = saved?.connectorsSetup ?? false;
    let completionPercent = saved?.completionPercent;

    if (this.backend.getStatus().healthy) {
      try {
        const res = await fetch(`${this.backend.getUrl()}/setup/status`, {
          signal: AbortSignal.timeout(5000),
        });
        if (res.ok) {
          const data = (await res.json()) as {
            completion_percent?: number;
            checks?: Record<string, boolean>;
          };
          completionPercent = data.completion_percent;
          profileCreated = Boolean(data.checks?.first_business_profile);
          connectorsSetup = Boolean(
            data.checks?.ollama && data.checks?.qdrant
          );
        }
      } catch {
        // backend not ready
      }
    }

    return {
      ollamaInstalled: ollamaStatus.installed,
      modelInstalled: brain.installed,
      profileCreated,
      connectorsSetup,
      setupComplete: Boolean(saved?.setupComplete),
      completionPercent,
    };
  }

  async runBootstrap(): Promise<SetupState> {
    const home = getLuminaraHome();
    fs.mkdirSync(home, { recursive: true });

    let state: SetupState = {
      ollamaInstalled: false,
      modelInstalled: false,
      profileCreated: false,
      connectorsSetup: false,
      setupComplete: false,
    };

    try {
      // 1. Backend + dirs
      const backendStatus = await this.backend.start();
      if (backendStatus.healthy) {
        await this.apiPost("/setup/bootstrap", { force: false });
      }

      // 2. Ollama
      let ollamaDetected = this.ollama.detect();
      if (!ollamaDetected.installed && this.ollama.hasEmbeddedInstaller()) {
        await this.ollama.installFromEmbedded();
        ollamaDetected = this.ollama.detect();
      }
      state.ollamaInstalled = ollamaDetected.installed;
      if (ollamaDetected.installed) {
        await this.ollama.ensureRunning();
        await this.apiPost("/setup/install-ollama", {});
      }

      // 3. Model
      const brain = await this.ollama.checkLuminaraBrain();
      state.modelInstalled = brain.installed;
      if (!brain.installed && ollamaDetected.installed) {
        const pull = await this.ollama.pullModel("luminara-brain-fast");
        state.modelInstalled = pull.success;
        if (pull.success) {
          await this.apiPost("/setup/pull-model", { model: "luminara-brain-fast" });
        }
      }

      // 4. Setup status from API
      const statusRes = await fetch(`${this.backend.getUrl()}/setup/status`);
      if (statusRes.ok) {
        const status = (await statusRes.json()) as {
          completion_percent?: number;
          checks?: Record<string, boolean>;
        };
        state.completionPercent = status.completion_percent;
        state.profileCreated = Boolean(status.checks?.first_business_profile);
        state.connectorsSetup = Boolean(status.checks?.qdrant);
      }

      state.setupComplete =
        state.ollamaInstalled &&
        state.modelInstalled &&
        (state.profileCreated || (state.completionPercent ?? 0) >= 70);

      if (state.setupComplete) {
        this.markComplete(state);
      } else {
        this.writePartial(state);
      }
    } catch (err) {
      state.error = err instanceof Error ? err.message : String(err);
      this.writePartial(state);
    }

    return state;
  }

  markComplete(state: SetupState): void {
    const file = getAppStatePath();
    fs.mkdirSync(path.dirname(file), { recursive: true });
    const payload: AppStateFile = {
      ...state,
      setupComplete: true,
      version: 1,
      completedAt: new Date().toISOString(),
    };
    fs.writeFileSync(file, JSON.stringify(payload, null, 2), "utf-8");
    markSetupComplete();
  }

  private writePartial(state: SetupState): void {
    const file = getAppStatePath();
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(
      file,
      JSON.stringify({ ...state, setupComplete: false, version: 1 }, null, 2),
      "utf-8"
    );
  }

  private async apiPost(path: string, body: unknown): Promise<void> {
    const res = await fetch(`${this.backend.getUrl()}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(120_000),
    });
    if (!res.ok) {
      const text = await res.text();
      throw new Error(`${path} failed: ${res.status} ${text}`);
    }
  }
}
