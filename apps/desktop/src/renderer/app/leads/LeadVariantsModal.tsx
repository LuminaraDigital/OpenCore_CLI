import { useState } from "react";

import { friendlyError } from "../../lib/api/client";
import {
  applyEmailVariant,
  draftLeadVariants,
  type EmailVariant,
  type LeadRow,
} from "../../lib/api/leads-api";

type Props = {
  lead: LeadRow;
  open: boolean;
  onClose: () => void;
  onDone: () => void;
  outreachGoal?: string;
  outreachRoleId?: string;
  exampleMessages?: string[];
};

export function LeadVariantsModal({
  lead,
  open,
  onClose,
  onDone,
  outreachGoal,
  outreachRoleId,
  exampleMessages,
}: Props) {
  const [variants, setVariants] = useState<EmailVariant[]>([]);
  const [research, setResearch] = useState<Record<string, unknown> | null>(null);
  const [tavily, setTavily] = useState<boolean | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [picked, setPicked] = useState<number | null>(null);

  if (!open) return null;

  const generate = async () => {
    setBusy(true);
    setError(null);
    setVariants([]);
    try {
      const res = await draftLeadVariants(lead.id, {
        outreach_goal: outreachGoal,
        outreach_role_id: outreachRoleId,
        example_messages: exampleMessages,
      });
      setVariants(res.variants);
      setResearch(res.research ?? null);
      setTavily(res.tavily_configured ?? null);
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(false);
    }
  };

  const apply = async (idx: number) => {
    const v = variants[idx];
    if (!v) return;
    setBusy(true);
    setError(null);
    try {
      await applyEmailVariant(lead.id, {
        angle: v.angle,
        markdown: v.markdown,
        subject_variants: v.subject_variants,
      });
      setPicked(idx);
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
        className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 className="font-heading text-xl text-[var(--gold)]">
          A/B variants — {lead.business_name}
        </h2>
        <p className="mt-1 text-sm text-[var(--text-secondary)]">
          OBLITERATUS / Luminara Brain writes three angles (pain, opportunity, social proof).
          Pick one to create the send approval.
        </p>
        {tavily === false && (
          <p className="mt-2 text-xs text-amber-300">
            Add TAVILY_API_KEY to ~/.luminara/.env for LinkedIn, Maps reviews, and news enrichment.
          </p>
        )}

        <button
          type="button"
          className="btn-gold mt-4 text-sm"
          disabled={busy}
          onClick={() => void generate()}
        >
          {variants.length ? "Regenerate 3 variants" : "Generate 3 variants"}
        </button>

        {research && (
          <details className="mt-3 text-xs text-[var(--text-muted)]">
            <summary className="cursor-pointer text-[var(--gold)]">Research signals</summary>
            <pre className="mt-2 max-h-32 overflow-auto rounded bg-[var(--bg-hover)] p-2">
              {JSON.stringify(research, null, 2)}
            </pre>
          </details>
        )}

        <div className="mt-4 grid gap-3 md:grid-cols-3">
          {variants.map((v, i) => (
            <div
              key={v.angle}
              className={`rounded-lg border p-3 ${
                picked === i
                  ? "border-[var(--gold)]"
                  : "border-[var(--border)] bg-[var(--bg-hover)]"
              }`}
            >
              <p className="font-heading text-xs uppercase text-[var(--gold)]">{v.label}</p>
              <p className="mt-1 font-mono text-[10px] text-[var(--text-muted)]">
                {(v.subject_variants || []).slice(0, 2).join(" · ")}
              </p>
              <p className="mt-2 line-clamp-6 whitespace-pre-wrap font-body text-xs text-[var(--text-secondary)]">
                {v.body_markdown}
              </p>
              <button
                type="button"
                className="btn-ghost mt-3 w-full text-xs"
                disabled={busy}
                onClick={() => void apply(i)}
              >
                Use this variant
              </button>
            </div>
          ))}
        </div>

        {error && <p className="mt-3 text-sm text-[var(--danger)]">{error}</p>}
        <button type="button" className="btn-ghost mt-4 text-sm" onClick={onClose}>
          Close
        </button>
      </div>
    </div>
  );
}
