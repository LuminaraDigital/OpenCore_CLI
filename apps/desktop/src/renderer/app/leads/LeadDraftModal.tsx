import { useCallback, useEffect, useState } from "react";

import { friendlyError } from "../../lib/api/client";
import {
  checkLeadDraft,
  draftLeadEmail,
  fetchEmailTemplates,
  fetchOutreachRoles,
  type DraftDeliverability,
  type EmailTemplateInfo,
  type LeadRow,
  type OutreachRole,
} from "../../lib/api/leads-api";

type Props = {
  lead: LeadRow;
  open: boolean;
  onClose: () => void;
  onDone: () => void;
};

export function LeadDraftModal({ lead, open, onClose, onDone }: Props) {
  const [roles, setRoles] = useState<OutreachRole[]>([]);
  const [roleId, setRoleId] = useState("b2b_sales");
  const [goal, setGoal] = useState("");
  const [examples, setExamples] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [deliverability, setDeliverability] = useState<DraftDeliverability | null>(null);
  const [emailTemplates, setEmailTemplates] = useState<EmailTemplateInfo[]>([]);
  const [emailTemplateId, setEmailTemplateId] = useState("outreach_3d");

  const loadRoles = useCallback(async () => {
    try {
      const r = await fetchOutreachRoles();
      setRoles(r);
      const b2b = r.find((x) => x.id === "b2b_sales");
      if (b2b && !goal) setGoal(b2b.default_goal);
    } catch {
      /* optional */
    }
  }, [goal]);

  useEffect(() => {
    if (open) {
      void loadRoles();
      void fetchEmailTemplates().then(setEmailTemplates).catch(() => setEmailTemplates([]));
    }
  }, [open, loadRoles]);

  useEffect(() => {
    const r = roles.find((x) => x.id === roleId);
    if (r && !goal) setGoal(r.default_goal);
  }, [roleId, roles, goal]);

  if (!open) return null;

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      const exampleList = examples
        .split("\n")
        .map((s) => s.trim())
        .filter(Boolean);
      await draftLeadEmail(lead.id, {
        outreach_goal: goal.trim() || undefined,
        outreach_role_id: roleId,
        example_messages: exampleList.length ? exampleList : undefined,
      });
      try {
        setDeliverability(await checkLeadDraft(lead.id));
      } catch {
        setDeliverability(null);
      }
      onDone();
      onClose();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-6"
      onClick={onClose}
    >
      <div
        className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 className="font-heading text-xl text-[var(--gold)]">
          AI draft — {lead.business_name}
        </h2>
        <p className="mt-1 text-sm text-[var(--text-secondary)]">
          Uses Business DNA, live research gaps, and your goal. Creates an approval to send.
        </p>

        <label className="mt-4 block text-xs text-[var(--text-muted)]">Outreach role</label>
        <select className="input mt-1 w-full" value={roleId} onChange={(e) => setRoleId(e.target.value)}>
          {roles.map((r) => (
            <option key={r.id} value={r.id}>
              {r.name}
            </option>
          ))}
        </select>

        <label className="mt-3 block text-xs text-[var(--text-muted)]">HTML template</label>
        <select
          className="input mt-1 w-full"
          value={emailTemplateId}
          onChange={(e) => setEmailTemplateId(e.target.value)}
        >
          {emailTemplates.length === 0 ? (
            <option value="outreach_3d">3D Interactive (default)</option>
          ) : (
            emailTemplates.map((t) => (
              <option key={t.id} value={t.id}>
                {t.name}
              </option>
            ))
          )}
        </select>
        <p className="mt-1 text-[10px] text-[var(--text-muted)]">
          Black &amp; gold layouts with hover cards — best in Apple Mail and Gmail web.
        </p>

        <label className="mt-3 block text-xs text-[var(--text-muted)]">Goal</label>
        <input
          className="input mt-1 w-full"
          value={goal}
          onChange={(e) => setGoal(e.target.value)}
          placeholder="What should this email achieve?"
        />

        <label className="mt-3 block text-xs text-[var(--text-muted)]">
          Example messages (one per line)
        </label>
        <textarea
          className="input mt-1 min-h-[100px] w-full font-mono text-xs"
          value={examples}
          onChange={(e) => setExamples(e.target.value)}
          placeholder="Paste 1–3 emails you like the tone of"
        />

        {error && (
          <p className="mt-3 text-sm text-red-300">{error}</p>
        )}

        <div className="mt-6 flex gap-2">
          <button type="button" className="btn-gold" disabled={busy} onClick={() => void submit()}>
            {busy ? "Drafting…" : "Generate draft"}
          </button>
          <button type="button" className="btn-ghost" onClick={onClose}>
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
}
