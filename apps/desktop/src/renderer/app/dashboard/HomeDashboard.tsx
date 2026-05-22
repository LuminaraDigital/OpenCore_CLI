import { useCallback, useEffect, useState } from "react";

import { friendlyError } from "../../lib/api/client";
import {
  fetchDashboardSummary,
  type DashboardSummary,
} from "../../lib/api/dashboard-api";

type Props = {
  profileId: string;
  onAskAgent: (prompt: string) => void;
  onViewApprovals: () => void;
  onViewReports: () => void;
  onViewLeads: () => void;
  onViewConnectors: () => void;
  pendingApprovals?: number;
  pendingLeads?: number;
};

const SUGGESTIONS = [
  "What should I focus on this week?",
  "Show me leads ready for outreach",
  "Summarize my marketing performance",
  "What needs my approval right now?",
];

export function HomeDashboard({
  profileId,
  onAskAgent,
  onViewApprovals,
  onViewReports,
  onViewLeads,
  onViewConnectors,
  pendingApprovals = 0,
  pendingLeads = 0,
}: Props) {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setSummary(await fetchDashboardSummary(profileId));
    } catch (err) {
      setError(friendlyError(err));
    }
  }, [profileId]);

  useEffect(() => {
    void load();
  }, [load]);

  const reportReady = summary?.reportStatus === "ready";
  const actionCount = summary?.actionCount ?? 0;

  return (
    <div className="home-dashboard flex h-full flex-col overflow-y-auto">
      <header className="home-hero border-b border-[var(--border)] px-8 py-10">
        <p className="text-xs uppercase tracking-[0.2em] text-[var(--gold)]">
          Your marketing workspace
        </p>
        <h1 className="mt-2 font-heading text-4xl text-[var(--text-primary)]">
          Talk to your team. They handle the rest.
        </h1>
        <p className="mt-3 max-w-xl font-body text-base text-[var(--text-secondary)]">
          Use the chat on the right for leads, campaigns, reports, and approvals.
          Everything updates in real time — no technical setup required.
        </p>
      </header>

      {error && (
        <p className="mx-8 mt-4 rounded-lg border border-[var(--danger)]/40 bg-[var(--danger)]/10 px-4 py-2 text-sm text-red-200">
          {error}
        </p>
      )}

      <div className="grid gap-4 px-8 py-6 sm:grid-cols-3">
        <button
          type="button"
          className="home-stat-card text-left"
          onClick={onViewApprovals}
        >
          <span className="home-stat-label">Needs approval</span>
          <span className="home-stat-value">{pendingApprovals}</span>
          <span className="home-stat-hint">Tap to review</span>
        </button>
        <button type="button" className="home-stat-card text-left" onClick={onViewLeads}>
          <span className="home-stat-label">Leads ready</span>
          <span className="home-stat-value">{summary?.leadsReady ?? pendingLeads}</span>
          <span className="home-stat-hint">Open lead pipeline</span>
        </button>
        <button type="button" className="home-stat-card text-left" onClick={onViewReports}>
          <span className="home-stat-label">Weekly report</span>
          <span className="home-stat-value">{reportReady ? "Ready" : "Soon"}</span>
          <span className="home-stat-hint">
            {actionCount > 0 ? `${actionCount} suggested actions` : "View intelligence"}
          </span>
        </button>
      </div>

      <section className="px-8 pb-4">
        <h2 className="font-heading text-lg text-[var(--text-primary)]">Try asking</h2>
        <div className="mt-3 flex flex-wrap gap-2">
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              type="button"
              className="home-chip"
              onClick={() => onAskAgent(s)}
            >
              {s}
            </button>
          ))}
        </div>
      </section>

      {(summary?.reportBullets?.length ?? 0) > 0 && (
        <section className="mx-8 mb-8 rounded-2xl border border-[var(--gold)]/25 bg-[var(--bg-card)] p-6">
          <h2 className="font-heading text-xl text-[var(--gold)]">This week at a glance</h2>
          <ul className="mt-3 space-y-2 font-body text-sm text-[var(--text-secondary)]">
            {summary!.reportBullets!.slice(0, 3).map((b) => (
              <li key={b} className="flex gap-2">
                <span className="text-[var(--gold)]">▸</span>
                {b}
              </li>
            ))}
          </ul>
          <button type="button" className="btn-ghost mt-4 text-sm" onClick={onViewReports}>
            Read full report →
          </button>
        </section>
      )}

      <section className="mx-8 mb-10 rounded-2xl border border-dashed border-[var(--border)] bg-[var(--bg-secondary)]/50 p-6">
        <h2 className="font-heading text-lg text-[var(--text-primary)]">Connect your tools</h2>
        <p className="mt-1 font-body text-sm text-[var(--text-muted)]">
          Link ad accounts, analytics, and email so the agent can work with live data.
          API keys are stored securely on your computer.
        </p>
        <button type="button" className="btn-gold mt-4" onClick={onViewConnectors}>
          Open connectors
        </button>
      </section>
    </div>
  );
}
