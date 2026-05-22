import { useCallback, useEffect, useState } from "react";

import {
  fetchTasks,
  subscribeKanbanStream,
  type KanbanTask,
} from "../../lib/api/kanban-api";
import { KanbanBoard } from "./KanbanBoard";
import { KanbanCardDetail } from "./KanbanCardDetail";
import { KanbanDispatcherPanel } from "./KanbanDispatcherPanel";
import { KanbanNaturalLanguageBar } from "./KanbanNaturalLanguageBar";
import { KanbanAddTask } from "./KanbanAddTask";
import { KanbanBudgetStrip } from "../../components/kanban/KanbanBudgetStrip";
import { ObsidianSyncIndicator } from "../../components/kanban/ObsidianSyncIndicator";
import "./kanban.css";

type Props = { profileId: string };

export function KanbanPage({ profileId }: Props) {
  const [tasks, setTasks] = useState<KanbanTask[]>([]);
  const [board, setBoard] = useState<string | undefined>();
  const [selected, setSelected] = useState<KanbanTask | null>(null);
  const [showAdd, setShowAdd] = useState(false);
  const [flippingId, setFlippingId] = useState<string | null>(null);

  const reload = useCallback(async () => {
    const { tasks: list } = await fetchTasks({ board, tenant: profileId });
    setTasks(list);
  }, [board, profileId]);

  useEffect(() => {
    void reload();
  }, [reload]);

  useEffect(() => {
    const unsub = subscribeKanbanStream((ev) => {
      if (ev.type === "task_completed") {
        const id = String(ev.payload.task_id || "");
        setFlippingId(id);
        setTimeout(() => setFlippingId(null), 700);
      }
      void reload();
    });
    return unsub;
  }, [reload]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "n" && !e.metaKey) setShowAdd(true);
      if (e.key === "Escape") {
        setSelected(null);
        setShowAdd(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  return (
    <div className="flex h-full min-h-0 flex-col bg-[#0d0d0d] text-white">
      <header className="flex flex-col gap-2 border-b border-[#2a2a2a] px-4 py-3">
        <div className="flex flex-wrap items-center gap-3">
        <KanbanNaturalLanguageBar profileId={profileId} board={board} onCreated={reload} />
        <button
          type="button"
          className="rounded bg-[#c9a84c] px-4 py-2 font-heading text-sm uppercase text-[#0d0d0d]"
          onClick={() => setShowAdd(true)}
        >
          Add Task
        </button>
        <ObsidianSyncIndicator board={board} />
        </div>
        <KanbanBudgetStrip />
      </header>
      <KanbanBoard tasks={tasks} onSelectTask={setSelected} flippingId={flippingId} />
      <KanbanDispatcherPanel />
      {selected && (
        <KanbanCardDetail
          task={selected}
          profileId={profileId}
          board={board}
          onClose={() => setSelected(null)}
          onUpdated={reload}
        />
      )}
      {showAdd && (
        <KanbanAddTask
          profileId={profileId}
          board={board}
          onClose={() => setShowAdd(false)}
          onCreated={reload}
        />
      )}
    </div>
  );
}
