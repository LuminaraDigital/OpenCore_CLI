import React from "react";
import ReactDOM from "react-dom/client";

import { App } from "./App";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { installLuminaraDevStub } from "./lib/luminara-dev-stub";
import "./styles/luminara-theme.css";
import "./styles/copilotkit-luminara.css";
import "./styles/home-dashboard.css";
import "./styles/agent-workspace.css";
import "./styles/onboarding.css";

const rootEl = document.getElementById("root");
if (!rootEl) {
  throw new Error("Missing #root element");
}

document.getElementById("boot-splash")?.remove();

installLuminaraDevStub();
const api = window.luminara;
if (!api) {
  console.warn("[luminara] preload bridge not ready — IPC features may fail");
}

ReactDOM.createRoot(rootEl).render(
  <React.StrictMode>
    <ErrorBoundary>
      <App />
    </ErrorBoundary>
  </React.StrictMode>
);
