import { useCallback, useEffect, useState } from "react";

import { friendlyError } from "../../lib/api/client";
import {
  fetchSwarmStatus,
  type SwarmAgentStatus,
  type SwarmStatusResponse,
} from "../../lib/api/swarms-api";

const WORKFLOW_LABELS: Record<string, string> = {
  concurrent: "CONCURRENT",
  mixture_of_agents: "MOA",
  sequential: "SEQUENTIAL",
  hierarchical: "HIERARCHICAL",
  router: "ROUTER",
};

function workflowBadge(type?: string) {
  if (!type) return "IDLE";
  return WORKFLOW_LABELS[type] ?? type.toUpperCase();
}

function AgentAvatar({
  agent,
  zIndex,
}: {
  agent: SwarmAgentStatus;
  zIndex: number;
}) {
  const initial = agent.name.slice(0, 1).toUpperCase();
  const pulsing = agent.status === "thinking" || agent.status === "executing";
  return (
    <div
      className="flex flex-col items-center"
      style={{
        transform: `translateZ(${zIndex * 12}px)`,
        zIndex: 10 + zIndex,
      }}
    >
      <div
        className={`flex h-11 w-11 items-center justify-center rounded-full bg-[var(--gold)] font-heading text-sm text-[#1a1a1a] shadow-lg ${
          pulsing
            ? "animate-pulse ring-2 ring-[var(--gold)] ring-offset-2 ring-offset-[#121212]"
            : ""
        }`}
        title={agent.status}
      >
        {initial}
      </div>
      <span className="mt-1 max-w-[64px] truncate font-body text-[10px] text-[var(--text-muted)]">
        {agent.name}
      </span>
    </div>
  );
}

/** Real-time swarm constellation — polls /swarms/status while active. */
export function SwarmActivity({ pollMs = 2000 }: { pollMs?: number }) {
  const [status, setStatus] = useState<SwarmStatusResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const s = await fetchSwarmStatus();
      setStatus(s);
      setError(null);
    } catch (err) {
      setError(friendlyError(err));
    }
  }, []);

  useEffect(() => {
    load();
    const id = setInterval(load, pollMs);
    return () => clearInterval(id);
  }, [load, pollMs]);

  if (error) {
    return (
      <div className="luminara-card p-4 text-sm text-[var(--danger)]">
        Swarm monitor: {error}
      </div>
    );
  }

  if (!status) {
    return (
      <div className="luminara-card p-4 text-sm text-[var(--text-muted)]">
        Loading swarm activity…
      </div>
    );
  }

  const agents = status.agents.length
    ? status.agents
    : [
        { id: "mgr", name: "Manager", status: "idle" as const },
        { id: "seo", name: "SEO", status: "idle" as const },
        { id: "ads", name: "Ads", status: "idle" as const },
      ];

  const pct =
    status.total > 0 ? Math.round((status.completed / status.total) * 100) : 0;

  return (
    <section
      className="luminara-card overflow-hidden p-4"
      style={{ perspective: "800px" }}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs uppercase tracking-wider text-[var(--text-muted)]">
          Swarm activity
        </p>
        <span className="rounded-full border border-[var(--gold)] px-2 py-0.5 font-mono text-[10px] text-[var(--gold)]">
          {workflowBadge(status.workflow_type)}
        </span>
      </div>

      {status.active ? (
        <p className="mt-2 font-body text-sm text-[var(--text-primary)]">
          {status.step || "Running…"}
        </p>
      ) : (
        <p className="mt-2 font-body text-sm text-[var(--text-secondary)]">
          No active swarm — workflows run from chat or API.
        </p>
      )}

      <p className="mt-1 font-body text-xs text-[var(--text-muted)]">
        Step {status.completed} of {status.total || "—"} · {pct}% ·{" "}
        {status.learnings_count} learnings this session
        {status.eta_seconds != null && ` · ~${status.eta_seconds}s ETA`}
      </p>

      <div
        className="relative mx-auto mt-4 flex min-h-[140px] max-w-md items-center justify-center gap-6"
        style={{ transformStyle: "preserve-3d" }}
      >
        <svg
          className="pointer-events-none absolute inset-0 h-full w-full"
          aria-hidden
        >
          {agents.slice(0, -1).map((a, i) => {
            const next = agents[i + 1];
            if (!next) return null;
            const x1 = 20 + i * (60 / Math.max(agents.length - 1, 1));
            const x2 = 20 + (i + 1) * (60 / Math.max(agents.length - 1, 1));
            return (
              <g key={`${a.id}-${next.id}`}>
                <line
                  x1={`${x1}%`}
                  y1="50%"
                  x2={`${x2}%`}
                  y2="50%"
                  stroke="#c9a84c"
                  strokeWidth="1.5"
                  opacity="0.55"
                />
                <circle r="3" fill="#c9a84c">
                  <animateMotion
                    dur="2.5s"
                    repeatCount="indefinite"
                    path={`M ${x1 * 4} 70 L ${x2 * 4} 70`}
                  />
                </circle>
              </g>
            );
          })}
        </svg>
        {agents.map((a, i) => (
          <AgentAvatar key={a.id} agent={a} zIndex={i} />
        ))}
      </div>

      {status.mock_mode && (
        <p className="mt-3 text-center font-body text-[10px] text-[var(--text-muted)]">
          Mock swarm mode (no Ollama required)
        </p>
      )}
    </section>
  );
}
