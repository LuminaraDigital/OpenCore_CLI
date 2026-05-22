import { ipcMain } from "electron";

import {
  isFirstRun,
  loadLuminaraState,
  markSetupComplete,
  resetLuminaraState,
  saveLuminaraState,
} from "../luminara_state.js";

export function registerLuminaraStateHandlers(): void {
  ipcMain.handle("luminara:state-get", () => loadLuminaraState());

  ipcMain.handle("luminara:state-save", (_event, patch: Record<string, unknown>) =>
    saveLuminaraState(patch)
  );

  ipcMain.handle("luminara:is-first-run", () => isFirstRun());

  ipcMain.handle("luminara:mark-setup-complete", () => markSetupComplete());

  ipcMain.handle("luminara:reset-setup", () => {
    resetLuminaraState();
  });
}
