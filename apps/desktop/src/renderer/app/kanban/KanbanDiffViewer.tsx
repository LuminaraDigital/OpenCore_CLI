import type { KanbanTask } from "../../lib/api/kanban-api";

type Props = { task: KanbanTask; profileId: string };

export function KanbanDiffViewer({ task }: Props) {
  const preview = task.logs_tail || task.body || "";
  return (
    <section>
      <h4 className="font-heading text-sm text-[#c9a84c]">Output preview</h4>
      <div className="mt-2 rounded border border-[#2a2a2a] bg-[#0d0d0d] p-3">
        <pre className="whitespace-pre-wrap font-body text-xs text-[#ddd]">{preview.slice(0, 4000)}</pre>
      </div>
      <p className="mt-2 text-[10px] text-[#666]">
        Workspace: {task.workspace_path || "—"}
      </p>
    </section>
  );
}
