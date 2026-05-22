export type SwarmAgent = {
  id: string;
  name: string;
  status: "idle" | "thinking" | "executing" | "done";
};

export type SwarmStatusArgs = {
  completed: number;
  total: number;
  agents: SwarmAgent[];
};

function AgentNode({ agent }: { agent: SwarmAgent }) {
  const statusRing =
    agent.status === "thinking"
      ? "animate-pulse ring-2 ring-[var(--gold)]"
      : agent.status === "executing"
        ? "ring-2 ring-[var(--gold)] ring-offset-2 ring-offset-[#1a1a1a] animate-spin"
        : agent.status === "done"
          ? "ring-2 ring-[var(--success)]"
          : "ring-1 ring-[var(--border)]";

  return (
    <div className="flex flex-col items-center gap-1">
      <div
        className={`flex h-12 w-12 items-center justify-center rounded-full bg-[#161616] text-xs font-heading text-[var(--gold)] ${statusRing}`}
        title={agent.status}
      >
        {agent.status === "done" ? "✓" : agent.name.slice(0, 2).toUpperCase()}
      </div>
      <span className="max-w-[72px] truncate font-body text-[10px] text-[var(--text-muted)]">
        {agent.name}
      </span>
    </div>
  );
}

export function SwarmStatusAction({ completed, total, agents }: SwarmStatusArgs) {
  const pct = total > 0 ? (completed / total) * 100 : 0;

  return (
    <article className="luminara-action-card">
      <p className="luminara-action-label">Swarm execution</p>
      <p className="mt-1 font-heading text-lg text-[var(--gold)]">
        {completed} of {total} tasks complete
      </p>
      <svg className="mx-auto my-3 block" width="120" height="64" viewBox="0 0 120 64">
        <path
          d="M 10 54 A 50 50 0 0 1 110 54"
          fill="none"
          stroke="#2a2a2a"
          strokeWidth="8"
          strokeLinecap="round"
        />
        <path
          d="M 10 54 A 50 50 0 0 1 110 54"
          fill="none"
          stroke="#c9a84c"
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={`${(pct / 100) * 157} 157`}
          className="transition-all duration-700"
        />
      </svg>
      <div className="relative flex flex-wrap justify-center gap-4 py-2">
        <svg className="pointer-events-none absolute inset-0 h-full w-full opacity-40">
          {agents.slice(0, -1).map((_, i) => (
            <line
              key={i}
              x1={`${20 + i * 25}%`}
              y1="50%"
              x2={`${35 + i * 25}%`}
              y2="50%"
              stroke="#c9a84c"
              strokeWidth="1"
              className="animate-pulse"
            />
          ))}
        </svg>
        {agents.map((a) => (
          <AgentNode key={a.id} agent={a} />
        ))}
      </div>
    </article>
  );
}
