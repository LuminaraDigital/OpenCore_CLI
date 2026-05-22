import { BrowserWindow, ipcMain } from "electron";

export function registerWindowHandlers(getMainWindow: () => BrowserWindow | null): void {
  ipcMain.on("luminara:window-minimize", () => {
    getMainWindow()?.minimize();
  });

  ipcMain.on("luminara:window-maximize", () => {
    const win = getMainWindow();
    if (!win) return;
    if (win.isMaximized()) {
      win.unmaximize();
    } else {
      win.maximize();
    }
  });

  ipcMain.on("luminara:window-close", () => {
    getMainWindow()?.close();
  });
}
