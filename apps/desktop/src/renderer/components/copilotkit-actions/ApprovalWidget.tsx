import { useState } from "react";

export type ApprovalWidgetArgs = {
  actionId: string;
  actionType?: string;
  title: string;
  description?: string;
  payloadPreview?: string;
  fullPayload?: string;
  paused?: boolean;
  onRespond?: (decision: "APPROVED" | "REJECTED" | "EDITED", edited?: string) => void;
};

const TYPE_ICONS: Record<string, string> = {
  SEND_EMAIL: "✉️",
  SEND_BULK_EMAILS: "📬",
  PUBLISH_CONTENT: "📝",
  CHANGE_AD: "📣",
  CHANGE_BUDGET: "💰",
};

export function ApprovalWidget({
  actionType = "ACTION",
  title,
  description,
  payloadPreview = "",
  fullPayload,
  paused = true,
  onRespond,
}: ApprovalWidgetArgs) {
  const [expanded, setExpanded] = useState(false);
  const [editing, setEditing] = useState(false);
  const [editText, setEditText] = useState(fullPayload || payloadPreview);

  const icon = TYPE_ICONS[actionType] ?? "⚡";
  const preview = (expanded ? fullPayload : payloadPreview)?.slice(0, expanded ? 2000 : 300);

  return (
    <div
      className="relative my-3 rounded-2xl border border-[var(--gold)]/40 p-4"
      style={{
        background: "linear-gradient(180deg, rgba(201,168,76,0.08) 0%, #1a1a1a 40%)",
        boxShadow: "0 0 40px rgba(201, 168, 76, 0.12)",
      }}
    >
      {paused && (
        <div
          className="absolute -left-3 top-4 flex h-10 w-10 items-center justify-center rounded-full border-2 border-[var(--gold)] bg-[#0d0d0d]"
          aria-hidden
        >
          <span className="inline-block h-6 w-6 animate-spin rounded-full border-2 border-[var(--gold)] border-t-transparent" />
        </div>
      )}
      <div className="flex items-start gap-3 pl-6">
        <span className="text-2xl">{icon}</span>
        <div className="min-w-0 flex-1">
          <p className="luminara-action-label">Approval required — agent paused</p>
          <h4 className="font-heading text-lg text-[var(--gold)]">{title}</h4>
          {description && (
            <p className="mt-1 font-body text-sm text-[var(--text-secondary)]">{description}</p>
          )}
        </div>
      </div>
      <pre className="mt-3 max-h-40 overflow-auto rounded-lg border border-[var(--border)] bg-black/40 p-3 font-body text-xs text-[var(--text-secondary)] whitespace-pre-wrap">
        {preview}
      </pre>
      {fullPayload && fullPayload.length > 300 && (
        <button
          type="button"
          className="mt-2 font-body text-xs text-[var(--gold)] hover:underline"
          onClick={() => setExpanded((e) => !e)}
        >
          {expanded ? "Collapse" : "Expand full preview"}
        </button>
      )}
      {editing && (
        <textarea
          className="luminara-copilot-input mt-3 w-full"
          rows={5}
          value={editText}
          onChange={(e) => setEditText(e.target.value)}
        />
      )}
      <div className="mt-4 flex flex-wrap gap-2">
        <button
          type="button"
          className="btn-gold transition-transform hover:scale-105"
          onClick={() => onRespond?.("APPROVED")}
        >
          Approve
        </button>
        <button
          type="button"
          className="rounded-lg border border-[var(--warning)] bg-[var(--warning)]/10 px-3 py-2 font-body text-sm text-[var(--warning)] transition hover:scale-[1.02]"
          onClick={() => {
            if (!editing) {
              setEditing(true);
              return;
            }
            onRespond?.("EDITED", editText);
          }}
        >
          {editing ? "Submit edit" : "Edit & Approve"}
        </button>
        <button
          type="button"
          className="rounded-lg border border-[var(--danger)]/60 px-3 py-2 font-body text-sm text-[var(--danger)] hover:bg-[var(--danger)]/10"
          onClick={() => onRespond?.("REJECTED")}
        >
          Reject
        </button>
      </div>
    </div>
  );
}
