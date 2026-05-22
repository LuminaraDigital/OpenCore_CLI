import { ipcMain } from "electron";

import { updateTrayIcon, type TrayIconState } from "../tray.js";

export function registerTrayHandlers(): void {
  ipcMain.handle("luminara:tray-set-icon", (_event, state: string) => {
    const allowed: TrayIconState[] = ["idle", "active", "alert", "error"];
    if (allowed.includes(state as TrayIconState)) {
      updateTrayIcon(state as TrayIconState);
    }
  });
}
