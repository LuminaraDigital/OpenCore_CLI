/**
 * Google OAuth in a child BrowserWindow — intercepts loopback redirect (http://localhost).
 */

import { BrowserWindow, ipcMain } from "electron";

export type OAuthCallbackPayload = {
  code: string;
  state: string;
  connector?: string;
};

let oauthWindow: BrowserWindow | null = null;

function isLoopbackHost(hostname: string): boolean {
  return hostname === "127.0.0.1" || hostname === "localhost";
}

function parseRedirect(url: string, redirectUri: string): OAuthCallbackPayload | null {
  try {
    const target = new URL(url);
    const code = target.searchParams.get("code");
    const state = target.searchParams.get("state");
    if (!code || !state) {
      return null;
    }
    if (target.searchParams.get("error")) {
      return null;
    }

    const expected = new URL(redirectUri);
    const targetLoopback = isLoopbackHost(target.hostname);
    const expectedLoopback = isLoopbackHost(expected.hostname);

    if (targetLoopback && expectedLoopback) {
      return { code, state };
    }

    const sameHost =
      target.protocol === expected.protocol && target.host === expected.host;
    const localhostAlias =
      targetLoopback &&
      expectedLoopback &&
      (target.port === expected.port || (!target.port && !expected.port));
    const pathMatch =
      target.pathname === expected.pathname ||
      target.pathname.startsWith(expected.pathname);

    if ((sameHost || localhostAlias) && pathMatch) {
      return { code, state };
    }
    if (url.startsWith("luminara://")) {
      return { code, state };
    }
    return null;
  } catch {
    return null;
  }
}

export function returnToRenderer(
  mainWindow: BrowserWindow | null,
  payload: OAuthCallbackPayload
): void {
  mainWindow?.webContents.send("luminara:oauth-callback", payload);
}

export function interceptCallback(
  win: BrowserWindow,
  redirectUri: string,
  onCode: (payload: OAuthCallbackPayload) => void
): void {
  const tryUrl = (url: string) => {
    const parsed = parseRedirect(url, redirectUri);
    if (parsed) {
      onCode(parsed);
    }
  };

  win.webContents.on("will-redirect", (_event, url) => tryUrl(url));
  win.webContents.on("will-navigate", (_event, url) => tryUrl(url));
  win.webContents.on("did-navigate", (_event, url) => tryUrl(url));
  win.webContents.setWindowOpenHandler(({ url }) => {
    tryUrl(url);
    return { action: "deny" };
  });
}

export async function openOAuthWindow(
  authUrl: string,
  redirectUri: string,
  mainWindow: BrowserWindow | null
): Promise<OAuthCallbackPayload | null> {
  if (oauthWindow && !oauthWindow.isDestroyed()) {
    oauthWindow.focus();
    void oauthWindow.loadURL(authUrl);
  } else {
    oauthWindow = new BrowserWindow({
      width: 520,
      height: 720,
      parent: mainWindow ?? undefined,
      modal: Boolean(mainWindow),
      show: true,
      title: "Connect account",
      webPreferences: {
        nodeIntegration: false,
        contextIsolation: true,
        sandbox: true,
      },
    });
    void oauthWindow.loadURL(authUrl);
  }

  return new Promise((resolve) => {
    if (!oauthWindow) {
      resolve(null);
      return;
    }

    let settled = false;
    const finish = (payload: OAuthCallbackPayload | null) => {
      if (settled) return;
      settled = true;
      if (oauthWindow && !oauthWindow.isDestroyed()) {
        oauthWindow.close();
      }
      oauthWindow = null;
      resolve(payload);
    };

    interceptCallback(oauthWindow, redirectUri, (payload) => {
      returnToRenderer(mainWindow, payload);
      finish(payload);
    });

    oauthWindow.on("closed", () => {
      oauthWindow = null;
      finish(null);
    });
  });
}

export function registerOAuthHandlers(getMainWindow: () => BrowserWindow | null): void {
  ipcMain.handle(
    "luminara:oauth-start",
    async (
      _event,
      args: { authUrl: string; redirectUri: string; connector?: string }
    ) => {
      const payload = await openOAuthWindow(
        args.authUrl,
        args.redirectUri,
        getMainWindow()
      );
      if (!payload) {
        return { success: false as const, reason: "cancelled" as const };
      }
      return {
        success: true as const,
        code: payload.code,
        state: payload.state,
        connector: args.connector,
      };
    }
  );
}
