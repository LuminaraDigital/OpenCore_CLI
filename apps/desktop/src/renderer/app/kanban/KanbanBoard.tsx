import { useMemo } from "react";

import type { KanbanTask } from "../../lib/api/kanban-api";
import { KanbanCard } from "./KanbanCard";

type Lane = { id: string; title: string; tasks: KanbanTask[] };

function bucketTasks(tasks: KanbanTask[]): Lane[] {
  const done = tasks
    .filter((t) => t.status === "done")
    .sort((a, b) => (b.completed_at || 0) - (a.completed_at || 0))
    .slice(0, 20);

  const inbox = tasks.filter((t) => t.status === "todo" && !t.assignee);
  const planned = tasks.filter((t) => t.status === "todo" && !!t.assignee);
  const ready = tasks.filter((t) => t.status === "ready");
  const running = tasks.filter((t) => t.status === "running");
  const approval = tasks.filter(
    (t) =>
      t.status === "blocked" &&
      ((t.body || "").includes("approval") || (t.body || "").includes("Pending approval"))
  );
  const review = tasks.filter(
    (t) =>
      t.status === "blocked" &&
      !approval.includes(t) &&
      (t.body || "").toLowerCase().includes("review")
  );
  const blockedOther = tasks.filter(
    (t) => t.status === "blocked" && !approval.includes(t) && !review.includes(t)
  );

  return [
    { id: "inbox", title: "Inbox", tasks: inbox },
    { id: "planned", title: "Planned", tasks: planned },
    { id: "ready", title: "Ready", tasks: ready },
    {
      id: "progress",
      title: "In Progress",
      tasks: [...running, ...blockedOther],
    },
    { id: "review", title: "Review", tasks: review },
    { id: "approval", title: "Approval Needed", tasks: approval },
    { id: "done", title: "Done", tasks: done },
  ];
}

type Props = {
  tasks: KanbanTask[];
  onSelectTask: (t: KanbanTask) => void;
  flippingId?: string | null;
};

export function KanbanBoard({ tasks, onSelectTask, flippingId }: Props) {
  const lanes = useMemo(() => bucketTasks(tasks), [tasks]);

  return (
    <div className="kanban-board flex flex-1 gap-4 overflow-x-auto overflow-y-hidden p-4">
      {lanes.map((lane) => (
        <section key={lane.id} className="kanban-lane flex flex-col">
          <header className="kanban-lane-header mb-3 flex items-center gap-2 text-sm">
            {lane.title}
            <span className="flex h-5 min-w-[20px] items-center justify-center rounded-full bg-[#c9a84c] px-1.5 text-xs text-[#0d0d0d]">
              {lane.tasks.length}
            </span>
          </header>
          {lane.id === "progress" ? (
            <AssigneeLanes tasks={lane.tasks} onSelect={onSelectTask} flippingId={flippingId} />
          ) : (
            <div className="flex flex-col gap-2">
              {lane.tasks.map((t) => (
                <KanbanCard
                  key={t.id}
                  task={t}
                  flipping={flippingId === t.id}
                  onClick={() => onSelectTask(t)}
                />
              ))}
            </div>
          )}
        </section>
      ))}
    </div>
  );
}

function AssigneeLanes({
  tasks,
  onSelect,
  flippingId,
}: {
  tasks: KanbanTask[];
  onSelect: (t: KanbanTask) => void;
  flippingId?: string | null;
}) {
  const byAssignee = useMemo(() => {
    const m = new Map<string, KanbanTask[]>();
    for (const t of tasks) {
      const a = t.assignee || "unassigned";
      if (!m.has(a)) m.set(a, []);
      m.get(a)!.push(t);
    }
    return m;
  }, [tasks]);

  return (
    <div className="flex flex-col gap-4">
      {[...byAssignee.entries()].map(([assignee, list]) => (
        <div key={assignee}>
          <p className="mb-2 font-heading text-xs uppercase tracking-wide text-[#c9a84c]">
            <span className="mr-2 inline-flex h-5 w-5 items-center justify-center rounded-full bg-[#c9a84c]/25 text-[10px]">
              {assignee.slice(0, 1).toUpperCase()}
            </span>
            {assignee.replace(/-/g, " ")}
          </p>
          <div className="flex flex-col gap-2">
            {list.map((t) => (
              <KanbanCard
                key={t.id}
                task={t}
                flipping={flippingId === t.id}
                onClick={() => onSelect(t)}
              />
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}
