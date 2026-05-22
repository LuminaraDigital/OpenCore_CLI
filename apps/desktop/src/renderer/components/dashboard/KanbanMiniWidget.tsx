import { useEffect, useState } from "react";

import {
  fetchTasks,
  subscribeKanbanStream,
  type KanbanTask,
} from "../../lib/api/kanban-api";

type Props = { profileId: string; onOpenBoard: () => void };

export function KanbanMiniWidget({ profileId, onOpenBoard }: Props) {
  const [tasks, setTasks] = useState<KanbanTask[]>([]);
  const [feed, setFeed] = useState<string[]>([]);

  useEffect(() => {
    void fetchTasks({ tenant: profileId }).then((r) => setTasks(r.tasks));
    return subscribeKanbanStream((ev) => {
      setFeed((f) => [`${ev.type}: ${JSON.stringify(ev.payload).slice(0, 60)}`, ...f].slice(0, 5));
      void fetchTasks({ tenant: profileId }).then((r) => setTasks(r.tasks));
    });
  }, [profileId]);

  const running = tasks.filter((t) => t.status === "running").length;
  const blocked = tasks.filter((t) => t.status === "blocked").length;
  const review = tasks.filter(
    (t) => t.status === "blocked" && (t.body || "").includes("approval")
  ).length;
  const doneWeek = tasks.filter((t) => t.status === "done").length;
  const needsAttention = review > 0 || blocked > 0;

  return (
    <div
      className={`luminara-card p-4 ${needsAttention ? "ring-1 ring-[#c9a84c]/60" : ""}`}
    >
      <div className="flex items-center justify-between">
        <h3 className="font-heading text-sm text-[var(--gold)]">Marketing board</h3>
        <button type="button" className="text-xs text-[var(--gold)]" onClick={onOpenBoard}>
          Open board →
        </button>
      </div>
      <p className="mt-2 font-body text-xs text-[var(--text-secondary)]">
        {running} running · {blocked} blocked · {review} in review · {doneWeek} done
      </p>
      <ul className="mt-2 space-y-1 font-body text-[10px] text-[var(--text-muted)]">
        {feed.map((line, i) => (
          <li key={i}>{line}</li>
        ))}
      </ul>
    </div>
  );
}
