import { useCallback, useEffect, useState } from "react";

import { actionTypeIcon } from "../../components/ui/Icons";
import {
  approveAllSafe,
  approveItem,
  fetchPendingApprovals,
  type ApprovalItem,
} from "../../lib/api/approvals-api";
import { friendlyError } from "../../lib/api/client";
import {
  fetchActionQueue,
  fetchDashboardSummary,
  type ActionQueueItem,
  type DashboardSummary,
} from "../../lib/api/dashboard-api";
import { fetchWithFallback } from "../../lib/api/fetch-with-fallback";
import { isDemoEnabled } from "../../lib/api/honest-mode";
import { MOCK_APPROVALS } from "../../lib/api/mock-data";
import { SwarmActivity } from "../../components/dashboard/SwarmActivity";
import { KanbanMiniWidget } from "../../components/dashboard/KanbanMiniWidget";

type Props = {
  profileId: string;
  onViewApprovals: () => void;
  onViewReports: () => void;
  onViewKanban?: () => void;
};

function StatusCard({
  title,
  value,
  sub,
  action,
}: {
  title: string;
  value: string;
  sub?: React.ReactNode;
  action?: React.ReactNode;
}) {
  return (
    <div className="luminara-card p-4">
      <p className="text-xs uppercase tracking-wider text-[var(--text-muted)]">{title}</p>
      <p className="mt-1 font-heading text-2xl text-[var(--text-primary)]">{value}</p>
      {sub && (
        <div className="mt-1 font-body text-xs text-[var(--text-secondary)]">{sub}</div>
      )}
      {action && <div className="mt-3">{action}</div>}
    </div>
  );
}

function effortClass(effort: string) {
  if (effort === "Quick Win") return "effort-quick";
  if (effort === "Project") return "effort-project";
  return "effort-moderate";
}

export function Dashboard({ profileId, onViewApprovals, onViewReports, onViewKanban }: Props) {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [actions, setActions] = useState<ActionQueueItem[]>([]);
  const [approvals, setApprovals] = useState<ApprovalItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [s, a, ap] = await Promise.all([
        fetchDashboardSummary(profileId),
        fetchActionQueue(profileId),
        fetchWithFallback(
          () => fetchPendingApprovals(profileId),
          isDemoEnabled() ? { approvals: MOCK_APPROVALS } : { approvals: [] }
        ),
      ]);
      setSummary(s);
      setActions(a);
      setApprovals(ap.approvals ?? []);
    } catch (err) {
      setError(friendlyError(err));
    }
  }, [profileId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleApproveAllSafe = async () => {
    setBusy(true);
    try {
      await approveAllSafe(profileId);
      await load();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(false);
    }
  };

  const reportLabel =
    summary?.reportStatus === "ready"
      ? "Ready"
      : summary?.reportStatus === "generating"
        ? "Generating…"
        : "Due Monday";

  const reportSub = summary?.reportLastAt
    ? `Last generated ${new Date(summary.reportLastAt).toLocaleString()}`
    : "Run weekly intelligence to generate";

  const pipeline = summary?.pipeline ?? {};
  const stages = ["DRAFTED", "APPROVED", "RESEARCHED"] as const;
  const total = stages.reduce((n, k) => n + (pipeline[k] ?? 0), 0);
  const max = Math.max(1, ...stages.map((k) => pipeline[k] ?? 0));

  return (
    <div className="flex h-full overflow-hidden">
      <div className="flex-1 overflow-y-auto p-6">
        {error && (
          <p className="mb-4 rounded-lg border border-[var(--danger)]/40 bg-[var(--danger)]/10 px-4 py-2 text-sm text-red-200">
            {error}
          </p>
        )}

        <div className="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatusCard
            title="Weekly Report"
            value={reportLabel}
            sub={reportSub}
            action={
              <button type="button" className="btn-ghost text-xs" onClick={onViewReports}>
                Read full report
              </button>
            }
          />
          <StatusCard
            title="Action Queue"
            value={`${summary?.actionCount ?? actions.length} actions`}
            sub={summary?.topAction?.title ?? "Prioritised by impact"}
          />
          <StatusCard
            title="Approvals Pending"
            value={String(summary?.approvalCount ?? approvals.length)}
            action={
              <button
                type="button"
                className="btn-gold text-xs"
                disabled={busy || !(summary?.approvalCount ?? approvals.length)}
                onClick={() => void handleApproveAllSafe()}
              >
                Approve all safe
              </button>
            }
          />
          <StatusCard
            title="Lead Pipeline"
            value={`${summary?.leadsReady ?? 0} leads ready`}
            sub={
              <div className="mt-2 flex gap-1">
                {stages.map((k) => (
                  <div
                    key={k}
                    className="h-2 flex-1 rounded-sm bg-[var(--gold-dim)]"
                    style={{
                      opacity: 0.35 + ((pipeline[k] ?? 0) / max) * 0.65,
                    }}
                    title={`${k}: ${pipeline[k] ?? 0}`}
                  />
                ))}
              </div>
            }
          />
        </div>

        <div className="mb-6 grid gap-4 lg:grid-cols-2">
          <SwarmActivity />
          {onViewKanban && (
            <KanbanMiniWidget profileId={profileId} onOpenBoard={onViewKanban} />
          )}
        </div>

        <section className="luminara-card mb-6 p-5">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h2 className="font-heading text-2xl text-[var(--gold)]">
                This Week&apos;s Intelligence
              </h2>
              <ul className="mt-3 space-y-2 font-body text-sm text-[var(--text-secondary)]">
                {(summary?.reportBullets ?? []).map((b) => (
                  <li key={b} className="flex gap-2">
                    <span className="text-[var(--gold)]">▸</span>
                    {b}
                  </li>
                ))}
              </ul>
            </div>
            <button type="button" className="btn-gold shrink-0 text-sm" onClick={onViewReports}>
              Read Full Report
            </button>
          </div>
          <hr className="luminara-divider-gold" />
        </section>

        <section>
          <h2 className="mb-4 font-heading text-2xl text-[var(--text-primary)]">
            Your Action Queue
          </h2>
          <ul className="space-y-3">
            {actions.map((item) => {
              const Icon = actionTypeIcon(item.type);
              return (
                <li
                  key={item.id}
                  className="luminara-card flex flex-wrap items-center gap-4 p-4"
                >
                  <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[var(--bg-hover)] text-[var(--gold)]">
                    <Icon />
                  </div>
                  <div className="min-w-0 flex-1">
                    <h3 className="font-heading text-lg text-[var(--text-primary)]">
                      {item.title}
                    </h3>
                    <p className="font-body text-sm text-[var(--text-secondary)]">
                      {item.description}
                    </p>
                    <p className="mt-1 font-body text-sm text-[var(--gold-light)]">
                      {item.estimated_impact}
                    </p>
                  </div>
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${effortClass(item.effort)}`}
                  >
                    {item.effort}
                  </span>
                  {item.draft_available && (
                    <span className="text-xs text-[var(--success)]">Draft ready</span>
                  )}
                  <div className="flex gap-2">
                    <button type="button" className="btn-gold text-xs">
                      Approve
                    </button>
                    <button type="button" className="btn-ghost text-xs">
                      View
                    </button>
                  </div>
                </li>
              );
            })}
          </ul>
        </section>
      </div>

      <aside
        className="hidden w-[var(--right-panel-width)] shrink-0 overflow-y-auto border-l border-[var(--border)] bg-[var(--bg-secondary)] p-4 lg:block"
      >
        <div className="mb-3 flex items-center justify-between">
          <h2 className="font-heading text-lg text-[var(--gold)]">Today&apos;s Approvals</h2>
          <button type="button" className="text-xs text-[var(--gold-light)]" onClick={onViewApprovals}>
            View all
          </button>
        </div>
        <ul className="space-y-2">
          {approvals.slice(0, 6).map((a) => (
            <li
              key={a.id}
              className="rounded-lg border border-[var(--border)] bg-[var(--bg-card)] p-3"
            >
              <p className="font-heading text-sm text-[var(--text-primary)]">{a.title}</p>
              <p className="mt-1 line-clamp-2 font-body text-xs text-[var(--text-muted)]">
                {a.body_preview || a.description}
              </p>
              {a.risk_level === "LOW" && (
                <button
                  type="button"
                  className="btn-gold mt-2 w-full text-xs"
                  onClick={() => void approveItem(a.id).then(load)}
                >
                  Approve
                </button>
              )}
            </li>
          ))}
        </ul>
      </aside>
    </div>
  );
}
