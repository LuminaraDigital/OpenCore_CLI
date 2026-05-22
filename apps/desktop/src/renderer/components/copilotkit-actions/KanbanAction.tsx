export type KanbanChip = {
  id: string;
  title: string;
  status: string;
  assignee?: string;
};

export type KanbanActionArgs = {
  planning: KanbanChip[];
  running: KanbanChip[];
  done: KanbanChip[];
  onViewBoard?: () => void;
};

const STATUS_COLOR: Record<string, string> = {
  todo: "#888",
  ready: "#6b9bd1",
  running: "#c9a84c",
  done: "#4ade80",
  blocked: "#e85454",
};

export function KanbanAction({ planning, running, done, onViewBoard }: KanbanActionArgs) {
  const col = (title: string, items: KanbanChip[]) => (
    <div className="flex-1">
      <p className="text-[10px] uppercase text-[#888]">{title}</p>
      <div className="mt-1 flex flex-wrap gap-1">
        {items.map((t) => (
          <span
            key={t.id}
            className="rounded px-1.5 py-0.5 text-[10px] text-[#0d0d0d]"
            style={{ background: STATUS_COLOR[t.status] || "#666" }}
            title={t.assignee}
          >
            {t.title.slice(0, 24)}
          </span>
        ))}
      </div>
    </div>
  );

  return (
    <article className="luminara-action-card">
      <p className="luminara-action-label">Kanban update</p>
      <div className="mt-2 flex gap-2">
        {col("Planning", planning)}
        {col("Running", running)}
        {col("Done", done)}
      </div>
      {onViewBoard && (
        <button
          type="button"
          className="mt-3 text-xs text-[var(--gold)]"
          onClick={onViewBoard}
        >
          View full board
        </button>
      )}
    </article>
  );
}
