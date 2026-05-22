import { execSync } from "node:child_process";
import os from "node:os";

import { ipcMain } from "electron";

export type SystemSpecs = {
  platform: NodeJS.Platform;
  windowsBuild: string;
  ramGb: number;
  freeDiskGb: number | null;
  isWindows10Plus: boolean;
};

function readWindowsFreeDiskGb(): number | null {
  try {
    const out = execSync(
      'powershell -NoProfile -Command "(Get-PSDrive C).Free / 1GB"',
      { encoding: "utf8", timeout: 8000, windowsHide: true }
    );
    const value = parseFloat(out.trim());
    return Number.isFinite(value) ? Math.round(value * 10) / 10 : null;
  } catch {
    return null;
  }
}

export function registerSystemHandlers(): void {
  ipcMain.handle("luminara:system-specs", (): SystemSpecs => {
    const ramGb = Math.round((os.totalmem() / 1024 ** 3) * 10) / 10;
    const release = os.release();
    const isWin = process.platform === "win32";
    const buildNum = parseFloat(release);

    return {
      platform: process.platform,
      windowsBuild: release,
      ramGb,
      freeDiskGb: isWin ? readWindowsFreeDiskGb() : null,
      isWindows10Plus: !isWin || buildNum >= 10,
    };
  });
}
