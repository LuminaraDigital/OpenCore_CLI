/**
 * Electron main process bootstrap.
 */

import { app, protocol } from "electron";

protocol.registerSchemesAsPrivileged([
  {
    scheme: "luminara",
    privileges: {
      standard: true,
      secure: true,
      supportFetchAPI: true,
    },
  },
]);

import { startApp } from "./app.js";

void startApp().catch((err) => {
  console.error("[luminara] fatal", err);
  app.exit(1);
});
