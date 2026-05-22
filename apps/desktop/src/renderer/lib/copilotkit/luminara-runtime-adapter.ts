/**
 * Luminara ↔ CopilotKit AG-UI runtime bridge.
 * Connects @copilotkit/react-core to the local FastAPI backend (no auth).
 */

export const LUMINARA_COPILOT_BASE = "http://127.0.0.1:8742";
export const LUMINARA_COPILOT_RUNTIME_URL = `${LUMINARA_COPILOT_BASE}/copilotkit`;
export const LUMINARA_COPILOT_STREAM_URL = `${LUMINARA_COPILOT_BASE}/copilotkit/stream`;
export const LUMINARA_COPILOT_ACTION_URL = `${LUMINARA_COPILOT_BASE}/copilotkit/action-response`;
export const LUMINARA_COPILOT_STATE_URL = `${LUMINARA_COPILOT_BASE}/copilotkit/state`;

export const LUMINARA_AGENT_ID = "luminara";

/** CopilotKit provider props — headless (no default UI chrome). */
export const luminaraCopilotKitProps = {
  runtimeUrl: LUMINARA_COPILOT_RUNTIME_URL,
  agent: LUMINARA_AGENT_ID,
  showDevConsole: false,
} as const;

export type ActionResponsePayload = {
  actionId: string;
  decision: "APPROVED" | "REJECTED" | "EDITED";
  editedPayload?: Record<string, unknown>;
  note?: string;
  threadId?: string;
  toolCallId?: string;
};

export async function postActionResponse(
  payload: ActionResponsePayload
): Promise<void> {
  const res = await fetch(LUMINARA_COPILOT_ACTION_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error(`action-response failed: ${res.status}`);
  }
}

export function isCopilotDemoMode(): boolean {
  if (import.meta.env.VITE_COPILOT_DEMO === "1") return true;
  if (typeof window !== "undefined") {
    return new URLSearchParams(window.location.search).get("demo") === "1";
  }
  return false;
}

/** Build runtime URL with optional demo query flag. */
export function resolveRuntimeUrl(): string {
  if (isCopilotDemoMode()) {
    return `${LUMINARA_COPILOT_RUNTIME_URL}?demo=1`;
  }
  return LUMINARA_COPILOT_RUNTIME_URL;
}

export async function checkCopilotBackend(): Promise<boolean> {
  try {
    const res = await fetch(`${LUMINARA_COPILOT_BASE}/health`, {
      signal: AbortSignal.timeout(2000),
    });
    return res.ok;
  } catch {
    return false;
  }
}
