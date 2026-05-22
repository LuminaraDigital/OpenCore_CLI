export type LeadCardArgs = {
  businessName: string;
  website?: string;
  industry?: string;
  fitScore?: number;
  researchNotes?: string;
  onDraftEmail?: () => void;
  onSkip?: () => void;
};

export function LeadCardAction({
  businessName,
  website,
  industry,
  fitScore = 5,
  researchNotes,
  onDraftEmail,
  onSkip,
}: LeadCardArgs) {
  const high = fitScore >= 8;
  const pct = Math.min(100, (fitScore / 10) * 100);

  return (
    <article
      className={`luminara-action-card ${high ? "luminara-action-card--high" : ""}`}
    >
      <p className="luminara-action-label">Qualified lead</p>
      <h4 className="mt-1 font-heading text-xl text-[var(--gold)]">{businessName}</h4>
      {website && (
        <p className="mt-1 font-body text-xs text-[var(--text-muted)]">{website}</p>
      )}
      {industry && (
        <p className="font-body text-sm text-[var(--text-secondary)]">{industry}</p>
      )}
      <div className="mt-3">
        <div className="mb-1 flex justify-between font-body text-xs text-[var(--text-secondary)]">
          <span>Fit score</span>
          <span className="text-[var(--gold)]">{fitScore}/10</span>
        </div>
        <div className="h-2 overflow-hidden rounded-full bg-[#161616]">
          <div
            className="h-full rounded-full bg-gradient-to-r from-[var(--gold-dim)] to-[var(--gold)]"
            style={{ width: `${pct}%` }}
          />
        </div>
      </div>
      {researchNotes && (
        <p className="mt-3 font-body text-sm text-[var(--text-secondary)]">{researchNotes}</p>
      )}
      <div className="mt-4 flex gap-2">
        <button type="button" className="btn-gold text-sm" onClick={onDraftEmail}>
          Draft Email
        </button>
        <button
          type="button"
          className="rounded-lg border border-[var(--border)] px-3 py-2 font-body text-sm text-[var(--text-muted)] hover:border-[var(--gold-dim)]"
          onClick={onSkip}
        >
          Skip
        </button>
      </div>
    </article>
  );
}
