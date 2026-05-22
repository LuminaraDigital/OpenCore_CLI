import { ipcMain } from "electron";

import {
  isRegisteredForStartup,
  registerStartupLaunch,
  unregisterStartupLaunch,
} from "../startup.js";
import { saveLuminaraState } from "../luminara_state.js";

export function registerStartupHandlers(): void {
  ipcMain.handle("luminara:startup-is-registered", () =>
    isRegisteredForStartup()
  );

  ipcMain.handle("luminara:startup-enable", () => {
    registerStartupLaunch();
    saveLuminaraState({ startupRegistered: true });
    return true;
  });

  ipcMain.handle("luminara:startup-disable", () => {
    unregisterStartupLaunch();
    saveLuminaraState({ startupRegistered: false });
    return true;
  });
}
