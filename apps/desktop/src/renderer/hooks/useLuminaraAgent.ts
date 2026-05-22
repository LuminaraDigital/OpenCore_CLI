import { useCallback, useEffect, useState } from "react";

import {
  LUMINARA_COPILOT_STATE_URL,
  LUMINARA_COPILOT_STREAM_URL,
} from "../lib/copilotkit/luminara-runtime-adapter";

export type LuminaraAgentState = {
  agentStatus: "ready" | "busy" | "error";
  currentTask: string | null;
  activeEmployees: string[];
  swarmProgress: {
    completed?: number;
    total?: number;
    agents?: { id: string; name: string; status: string }[];
  };
  pendingApprovals: number;
  unreadAgent: boolean;
};

const DEFAULT_STATE: LuminaraAgentState = {
  agentStatus: "ready",
  currentTask: null,
  activeEmployees: [],
  swarmProgress: {},
  pendingApprovals: 0,
  unreadAgent: false,
};

export function useLuminaraAgent(enabled = true) {
  const [state, setState] = useState<LuminaraAgentState>(DEFAULT_STATE);
  const [connected, setConnected] = useState(false);

  const applySnapshot = useCallback((snap: Record<string, unknown>) => {
    setState({
      agentStatus: (snap.agentStatus as LuminaraAgentState["agentStatus"]) || "ready",
      currentTask: (snap.currentTask as string) ?? null,
      activeEmployees: (snap.activeEmployees as string[]) ?? [],
      swarmProgress: (snap.swarmProgress as LuminaraAgentState["swarmProgress"]) ?? {},
      pendingApprovals: Number(snap.pendingApprovals ?? 0),
      unreadAgent: Boolean(snap.unreadAgent),
    });
  }, []);

  const clearUnread = useCallback(() => {
    setState((s) => ({ ...s, unreadAgent: false }));
  }, []);

  useEffect(() => {
    if (!enabled) return;

    let cancelled = false;
    void fetch(LUMINARA_COPILOT_STATE_URL)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (!cancelled && data) applySnapshot(data);
      })
      .catch(() => {});

    const es = new EventSource(LUMINARA_COPILOT_STREAM_URL);

    es.onopen = () => setConnected(true);
    es.onerror = () => setConnected(false);

    es.onmessage = (ev) => {
      try {
        const payload = JSON.parse(ev.data) as {
          type?: string;
          snapshot?: Record<string, unknown>;
        };
        if (payload.snapshot) {
          applySnapshot(payload.snapshot);
        }
      } catch {
        // ignore malformed
      }
    };

    return () => {
      cancelled = true;
      es.close();
    };
  }, [enabled, applySnapshot]);

  return {
    ...state,
    connected,
    clearUnread,
    setState,
  };
}
