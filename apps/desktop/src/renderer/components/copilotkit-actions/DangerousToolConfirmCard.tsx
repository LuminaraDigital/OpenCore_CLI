import { useState } from "react";

import { postActionResponse } from "../../lib/copilotkit/luminara-runtime-adapter";

export type DangerousToolConfirmArgs = {
  actionId: string;
  actionType?: string;
  title: string;
  description?: string;
  payloadPreview?: string;
  fullPayload?: string;
};

export function DangerousToolConfirmCard({
  actionId,
  actionType,
  title,
  description,
  payloadPreview = "",
  fullPayload,
}: DangerousToolConfirmArgs) {
  const [busy, setBusy] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const preview = (expanded ? fullPayload : payloadPreview)?.slice(
    0,
    expanded ? 4000 : 400
  );

  const respond = async (decision: "APPROVED" | "REJECTED") => {
    setBusy(true);
    try {
      await postActionResponse({
        actionId,
        decision,
        note: decision === "APPROVED" ? "User confirmed in UI" : "User declined",
      });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      className="relative my-3 rounded-2xl border border-amber-500/50 p-4"
      style={{
        background: "linear-gradient(180deg, rgba(245,158,11,0.1) 0%, #1a1a1a 45%)",
      }}
    >
      <p className="luminara-action-label text-amber-200/90">Confirm before running</p>
      <h4 className="font-heading text-lg text-[var(--gold)]">{title}</h4>
      {actionType && (
        <p className="mt-1 font-mono text-xs text-[var(--text-muted)]">{actionType}</p>
      )}
      {description && (
        <p className="mt-2 font-body text-sm text-[var(--text-secondary)]">{description}</p>
      )}
      {preview && (
        <pre className="mt-3 max-h-40 overflow-auto rounded-lg bg-black/40 p-3 font-mono text-xs text-[var(--text-muted)]">
          {preview}
        </pre>
      )}
      {fullPayload && fullPayload.length > (payloadPreview?.length ?? 0) && (
        <button
          type="button"
          className="mt-2 text-xs text-[var(--gold)] underline"
          onClick={() => setExpanded((e) => !e)}
        >
          {expanded ? "Show less" : "Show details"}
        </button>
      )}
      <div className="mt-4 flex flex-wrap gap-2">
        <button
          type="button"
          className="btn-primary text-sm"
          disabled={busy}
          onClick={() => void respond("APPROVED")}
        >
          {busy ? "Running…" : "Confirm & run"}
        </button>
        <button
          type="button"
          className="btn-ghost text-sm"
          disabled={busy}
          onClick={() => void respond("REJECTED")}
        >
          Cancel
        </button>
      </div>
    </div>
  );
}
