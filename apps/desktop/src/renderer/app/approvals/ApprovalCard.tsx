import type { ApprovalItem } from "../../lib/api/approvals-api";

const TYPE_ICONS: Record<string, string> = {
  SEND_EMAIL: "✉️",
  SEND_BULK_EMAILS: "📬",
  PUBLISH_CONTENT: "📝",
  CHANGE_AD: "📣",
  CHANGE_BUDGET: "💰",
  GENERATE_REPORT: "📊",
  RESEARCH_LEAD: "🔍",
  UPDATE_WEBSITE: "🌐",
};

function riskClass(level: string) {
  if (level === "HIGH") return "border-red-500/60 text-red-300 bg-red-950/40";
  if (level === "LOW") return "border-emerald-600/50 text-emerald-200 bg-emerald-950/30";
  return "border-amber-600/50 text-amber-200 bg-amber-950/30";
}

export function ApprovalCard({
  item,
  onApprove,
  onEdit,
  onReject,
  busy,
}: {
  item: ApprovalItem;
  onApprove: () => void;
  onEdit: () => void;
  onReject: () => void;
  busy?: boolean;
}) {
  const icon = TYPE_ICONS[item.type] ?? "⚡";
  const when = item.created_at ? new Date(item.created_at).toLocaleString() : "";

  return (
    <article className="rounded-xl border border-luminara-border bg-luminara-surface/80 p-4 shadow-lg">
      <div className="flex items-start gap-3">
        <span className="text-2xl" aria-hidden>
          {icon}
        </span>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="font-display text-lg text-luminara-gold">{item.title}</h3>
            <span
              className={`rounded px-2 py-0.5 font-body text-xs font-semibold uppercase ${riskClass(item.risk_level)}`}
            >
              {item.risk_level}
            </span>
          </div>
          <p className="mt-1 font-body text-sm text-white/80">{item.description}</p>
          <p className="mt-1 font-body text-xs text-luminara-muted">{when}</p>
        </div>
      </div>

      <p className="mt-3 rounded-lg border border-luminara-border/60 bg-black/30 p-3 font-body text-sm text-white/70">
        {item.body_preview || "No preview available."}
      </p>

      <button
        type="button"
        className="mt-2 font-body text-xs text-luminara-gold underline-offset-2 hover:underline"
        onClick={onEdit}
      >
        Preview full
      </button>

      <div className="mt-4 flex flex-wrap gap-2">
        <button
          type="button"
          disabled={busy}
          onClick={onApprove}
          className="rounded-lg bg-emerald-700 px-4 py-2 font-body text-sm font-semibold text-white hover:bg-emerald-600 disabled:opacity-50"
        >
          Approve
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={onEdit}
          className="rounded-lg bg-amber-700 px-4 py-2 font-body text-sm font-semibold text-white hover:bg-amber-600 disabled:opacity-50"
        >
          Edit then Approve
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={onReject}
          className="rounded-lg bg-red-900/80 px-4 py-2 font-body text-sm font-semibold text-red-100 hover:bg-red-800 disabled:opacity-50"
        >
          Reject
        </button>
      </div>
    </article>
  );
}
