import { ipcMain } from "electron";

import {
  detectInferenceBackend,
  type InferenceBackend,
} from "../inference_detector.js";
import { loadLuminaraState, saveLuminaraState } from "../luminara_state.js";

let cached: InferenceBackend | null = null;

export function registerInferenceHandlers(): void {
  ipcMain.handle("luminara:inference-detect", async () => {
    cached = await detectInferenceBackend();
    saveLuminaraState({
      inferenceBackend:
        cached.name === "none" ? null : cached.name,
      inferenceUrl: cached.url || null,
      modelInstalled: cached.hasLuminaraBrain,
    });
    return cached;
  });

  ipcMain.handle("luminara:inference-get-active", () => {
    if (cached) return cached;
    const state = loadLuminaraState();
    if (!state.inferenceBackend) {
      return {
        name: "none",
        url: "",
        modelsAvailable: [],
        hasLuminaraBrain: state.modelInstalled,
      } satisfies InferenceBackend;
    }
    return {
      name: state.inferenceBackend,
      url: state.inferenceUrl ?? "",
      modelsAvailable: [],
      hasLuminaraBrain: state.modelInstalled,
    } satisfies InferenceBackend;
  });
}
