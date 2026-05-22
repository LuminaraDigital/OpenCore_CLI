/**
 * Persisted first-run / boot state (Electron userData).
 */

import { app } from "electron";
import fs from "node:fs";
import path from "node:path";

export interface LuminaraState {
  setupComplete: boolean;
  setupVersion: string;
  ollamaInstalled: boolean;
  modelInstalled: boolean;
  modelTier: "fast" | "balanced" | "best" | null;
  inferenceBackend: "ollama" | "atomic-chat" | null;
  inferenceUrl: string | null;
  profileCreated: boolean;
  connectorsSetup: boolean;
  startupRegistered: boolean;
  firstRunComplete: boolean;
  hideToTrayNoticeShown: boolean;
  lastBootAt: string;
}

function stateFile(): string {
  return path.join(app.getPath("userData"), "luminara_state.json");
}

function defaultState(): LuminaraState {
  return {
    setupComplete: false,
    setupVersion: app.getVersion(),
    ollamaInstalled: false,
    modelInstalled: false,
    modelTier: null,
    inferenceBackend: null,
    inferenceUrl: null,
    profileCreated: false,
    connectorsSetup: false,
    startupRegistered: false,
    firstRunComplete: false,
    hideToTrayNoticeShown: false,
    lastBootAt: new Date().toISOString(),
  };
}

export function loadLuminaraState(): LuminaraState {
  try {
    const file = stateFile();
    if (fs.existsSync(file)) {
      const raw = fs.readFileSync(file, "utf-8");
      return { ...defaultState(), ...JSON.parse(raw) };
    }
  } catch {
    /* corrupted — start fresh */
  }
  return defaultState();
}

export function saveLuminaraState(updates: Partial<LuminaraState>): LuminaraState {
  const current = loadLuminaraState();
  const next: LuminaraState = {
    ...current,
    ...updates,
    lastBootAt: new Date().toISOString(),
  };
  fs.mkdirSync(path.dirname(stateFile()), { recursive: true });
  fs.writeFileSync(stateFile(), JSON.stringify(next, null, 2), "utf-8");
  return next;
}

export function isFirstRun(): boolean {
  return !loadLuminaraState().firstRunComplete;
}

export function markSetupComplete(): LuminaraState {
  return saveLuminaraState({
    setupComplete: true,
    firstRunComplete: true,
  });
}

export function resetLuminaraState(): void {
  const file = stateFile();
  if (fs.existsSync(file)) fs.unlinkSync(file);
}
