export type QueueItem = {
  id: string;
  type: string;
  title: string;
  impact: string;
  risk: string;
};

export type ActionQueueArgs = {
  actions: QueueItem[];
  onApproveItem?: (id: string) => void;
  onApproveAllSafe?: () => void;
};

const TYPE_ICON: Record<string, string> = {
  SEO: "🔍",
  ADS: "📣",
  EMAIL: "✉️",
  CONTENT: "📝",
  REPORT: "📊",
};

export function ActionQueueAction({
  actions,
  onApproveItem,
  onApproveAllSafe,
}: ActionQueueArgs) {
  return (
    <article className="luminara-action-card">
      <p className="luminara-action-label">Weekly action queue</p>
      <ul className="mt-3 space-y-2">
        {actions.map((item, i) => (
          <li
            key={item.id}
            className="flex items-center gap-3 rounded-lg border border-[var(--border)] bg-[#161616] p-3 animate-[shimmer_1.2s_ease-in-out]"
            style={{
              animationDelay: `${i * 120}ms`,
              backgroundImage:
                "linear-gradient(90deg, #161616 0%, #222 50%, #161616 100%)",
              backgroundSize: "200% 100%",
            }}
          >
            <span className="text-lg">{TYPE_ICON[item.type] ?? "⚡"}</span>
            <div className="min-w-0 flex-1">
              <p className="font-body text-sm text-white">{item.title}</p>
              <span className="font-body text-xs text-[var(--gold)]">{item.impact} impact</span>
            </div>
            <button
              type="button"
              className="shrink-0 rounded border border-[var(--gold-dim)] px-2 py-1 font-body text-xs text-[var(--gold)] hover:bg-[var(--gold)]/10"
              onClick={() => onApproveItem?.(item.id)}
            >
              Approve
            </button>
          </li>
        ))}
      </ul>
      <button type="button" className="btn-gold mt-4 w-full text-sm" onClick={onApproveAllSafe}>
        Approve All Safe
      </button>
    </article>
  );
}
