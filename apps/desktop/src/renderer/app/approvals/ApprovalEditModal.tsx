import { useEffect, useState } from "react";

import type { ApprovalItem } from "../../lib/api/approvals-api";

export function ApprovalEditModal({
  item,
  open,
  onClose,
  onSave,
  saving,
}: {
  item: ApprovalItem | null;
  open: boolean;
  onClose: () => void;
  onSave: (body: string, payload: Record<string, unknown>) => void;
  saving?: boolean;
}) {
  const [text, setText] = useState("");

  useEffect(() => {
    if (item) {
      const preview = item.payload_preview || {};
      const body =
        (preview.body as string) ||
        (preview.draft as string) ||
        (preview.markdown as string) ||
        item.body_preview ||
        "";
      setText(body);
    }
  }, [item]);

  if (!open || !item) return null;

  const chars = text.length;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <div className="max-h-[90vh] w-full max-w-2xl overflow-hidden rounded-xl border border-luminara-border bg-luminara-surface shadow-2xl">
        <header className="border-b border-luminara-border px-5 py-4">
          <h2 className="font-display text-xl text-luminara-gold">Edit before approve</h2>
          <p className="font-body text-sm text-luminara-muted">{item.title}</p>
        </header>
        <div className="p-5">
          <textarea
            className="h-64 w-full resize-y rounded-lg border border-luminara-border bg-black/40 p-3 font-body text-sm text-white focus:border-luminara-gold focus:outline-none"
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
          <p className="mt-2 font-body text-xs text-luminara-muted">{chars} characters</p>
        </div>
        <footer className="flex justify-end gap-2 border-t border-luminara-border px-5 py-4">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-luminara-border px-4 py-2 font-body text-sm text-white/80"
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={saving}
            onClick={() =>
              onSave(text, {
                ...item.payload_preview,
                body: text,
                draft: text,
              })
            }
            className="rounded-lg bg-amber-700 px-4 py-2 font-body text-sm font-semibold text-white disabled:opacity-50"
          >
            Approve with these edits
          </button>
        </footer>
      </div>
    </div>
  );
}
