import type { KanbanTask } from "../../lib/api/kanban-api";

const ASSIGNEE_BORDER: Record<string, string> = {
  "lead-gen-specialist": "#c9a84c",
  "sales-coach": "#e8a030",
  "seo-specialist": "#4ecdc4",
  "ads-manager": "#e85454",
  "analytics-analyst": "#6b9bd1",
  "content-strategist": "#c77dff",
  "marketing-manager": "#f0d78a",
};

function relTime(ts?: number) {
  if (!ts) return "";
  const m = Math.floor((Date.now() / 1000 - ts) / 60);
  if (m < 60) return `${m}m ago`;
  return `${Math.floor(m / 60)}h ago`;
}

type Props = {
  task: KanbanTask;
  onClick?: () => void;
  flipping?: boolean;
};

export function KanbanCard({ task, onClick, flipping }: Props) {
  const border = ASSIGNEE_BORDER[task.assignee || ""] || "#c9a84c";
  const running = task.status === "running";
  const blocked = task.status === "blocked";
  const review =
    blocked &&
    (task.body || "").toLowerCase().includes("review") &&
    !(task.body || "").toLowerCase().includes("approval");

  let cls = "kanban-card cursor-pointer border-l-[3px]";
  if (flipping) cls += " kanban-flip-done";
  else if (running) cls += " kanban-card--running";
  else if (blocked && !review) cls += " kanban-card--blocked";
  else if (review) cls += " kanban-card--review";

  const initial = (task.assignee || "?").slice(0, 1).toUpperCase();

  return (
    <article
      className={cls}
      style={{ borderLeftColor: running || blocked || review ? undefined : border }}
      onClick={onClick}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => e.key === "Enter" && onClick?.()}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="font-mono text-[10px] text-[#8a6e2e]">{task.id}</span>
          {task.priority != null && task.priority > 0 && (
            <span className="rounded bg-[#c9a84c]/20 px-1 text-[10px] text-[#c9a84c]">
              P{task.priority}
            </span>
          )}
        </div>
        <div className="flex items-center gap-1">
          {running && (
            <>
              <span className="kanban-heartbeat" title="Live" />
              <span className="rounded-full bg-[#c9a84c]/20 px-1.5 py-0.5 text-[9px] uppercase text-[#c9a84c]">
                Live
              </span>
            </>
          )}
          {review && (
            <span className="rounded-full bg-[#e8a030]/20 px-1.5 py-0.5 text-[9px] text-[#e8a030]">
              Review
            </span>
          )}
          {blocked && !review && (
            <span className="text-[#e85454]" title="Blocked">
              ⚠
            </span>
          )}
          <span
            className="flex h-6 w-6 items-center justify-center rounded-full bg-[#c9a84c]/30 text-[10px] font-heading text-[#c9a84c]"
            title={task.assignee}
          >
            {initial}
          </span>
        </div>
      </div>
      <h3 className="mt-2 line-clamp-2 font-heading text-[15px] text-white">{task.title}</h3>
      {task.body && (
        <p className="mt-1 line-clamp-1 font-body text-xs text-[#888]">{task.body}</p>
      )}
      <div className="mt-2 flex items-center justify-between gap-2 font-body text-[10px] text-[#666]">
        <span className="rounded bg-[#2a2a2a] px-1.5 py-0.5 text-[#c9a84c]">
          {task.tenant || "default"}
        </span>
        <span>{relTime(task.created_at)}</span>
      </div>
    </article>
  );
}
