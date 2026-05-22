/**
 * Register Luminara to launch at OS login (production builds only).
 */

import { app } from "electron";

const LOGIN_NAME = "Luminara";

export function registerStartupLaunch(): void {
  if (!app.isPackaged) return;

  app.setLoginItemSettings({
    openAtLogin: true,
    openAsHidden: true,
    name: LOGIN_NAME,
    path: app.getPath("exe"),
    args: ["--startup"],
  });
}

export function unregisterStartupLaunch(): void {
  app.setLoginItemSettings({
    openAtLogin: false,
    name: LOGIN_NAME,
  });
}

export function isRegisteredForStartup(): boolean {
  return app.getLoginItemSettings().openAtLogin;
}

export function isStartupLaunch(argv = process.argv): boolean {
  return argv.includes("--startup");
}
