import { useCallback, useEffect, useState } from "react";

import { fetchActionQueue, type ActionQueueItem } from "../../lib/api/dashboard-api";
import { fetchLatestReport } from "../../lib/api/reports-api";
import { fetchTaskProof } from "../../lib/api/provenance-api";
import { PeerComparisonSection } from "../../components/exchange/PeerComparisonSection";
import { getDemoWeekData, isPortalDemoMode } from "../../lib/api/client-portal-api";

type Tab = "changed" | "todo" | "wins" | "done";

type Props = { profileId: string; onAsk?: (prompt: string) => void };

export function ClientThisWeek({ profileId, onAsk }: Props) {
  const [tab, setTab] = useState<Tab>("changed");
  const [actions, setActions] = useState<ActionQueueItem[]>([]);
  const demo = getDemoWeekData();

  const load = useCallback(async () => {
    if (isPortalDemoMode()) return;
    try {
      setActions(await fetchActionQueue(profileId));
    } catch {
      setActions([]);
    }
  }, [profileId]);

  useEffect(() => {
    void load();
    if (!isPortalDemoMode()) {
      void fetchLatestReport(profileId).catch(() => {});
    }
  }, [load, profileId]);

  const quickWins = isPortalDemoMode() ? demo.quick_wins : actions.filter((a) => a.effort === "Quick Win");
  const todoItems = isPortalDemoMode()
    ? demo.actions
    : actions.slice(0, 5).map((a) => ({
        id: a.id,
        title: a.title,
        impact: a.estimated_impact,
        effort: a.effort.toLowerCase() as "quick" | "moderate" | "project",
      }));

  return (
    <div>
      <h1 className="font-heading text-2xl text-[var(--cp-gold-soft)] mb-2">This week</h1>
      <p className="text-sm text-[var(--cp-text-muted)] mb-6">
        What changed in your marketing — in plain English.
      </p>

      <PeerComparisonSection profileId={profileId} />

      <div className="client-portal-tabs mt-8">
        {(
          [
            ["changed", "What Changed"],
            ["todo", "What To Do"],
            ["wins", "Quick Wins"],
            ["done", "Done This Week"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            className={`client-portal-tab ${tab === id ? "client-portal-tab--active" : ""}`}
            onClick={() => setTab(id)}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === "changed" && (
        <div className="space-y-4">
          <div className="client-portal-metric">
            <p className="text-[var(--cp-text)]">{demo.traffic_summary}</p>
          </div>
          <div className="client-portal-metric">
            <p className="text-[var(--cp-text)]">{demo.ads_summary}</p>
          </div>
        </div>
      )}

      {tab === "todo" && (
        <ul className="space-y-3">
          {todoItems.map((item) => (
            <li
              key={item.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--cp-border)] bg-[var(--cp-bg-card)] p-4"
            >
              <div>
                <p className="font-medium">{item.title}</p>
                <p className="text-sm text-[var(--cp-text-muted)]">{item.impact}</p>
                <span className="mt-1 inline-block rounded px-2 py-0.5 text-[10px] uppercase bg-[var(--cp-border)]">
                  {item.effort}
                </span>
              </div>
              <div className="flex gap-2">
                <button type="button" className="client-portal-btn-gold text-sm">
                  Approve
                </button>
                <button
                  type="button"
                  className="client-portal-btn-ghost text-sm"
                  onClick={() => onAsk?.(`Tell me more about: ${item.title}`)}
                >
                  Ask about this
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}

      {tab === "wins" && (
        <div className="grid gap-4 sm:grid-cols-2">
          {quickWins.map((q) => {
            const impact =
              "impact" in q ? q.impact : "estimated_impact" in q ? q.estimated_impact : "";
            const minutes = "minutes" in q ? q.minutes : undefined;
            return (
            <button
              key={q.id}
              type="button"
              className="client-portal-btn-gold text-left p-5 min-h-[100px]"
            >
              <p className="font-heading text-lg">{q.title}</p>
              <p className="text-sm opacity-90 mt-1">{impact}</p>
              {minutes != null && (
                <p className="text-xs mt-2 opacity-75">~{minutes} min</p>
              )}
            </button>
            );
          })}
        </div>
      )}

      {tab === "done" && (
        <ul className="space-y-2">
          {demo.done.map((d) => (
            <li
              key={d.task_id}
              className="flex justify-between rounded-lg border border-[var(--cp-border)] px-4 py-3 text-sm"
            >
              <span>{d.title}</span>
              <button
                type="button"
                className="text-[var(--cp-gold-soft)] underline"
                onClick={() => void fetchTaskProof(d.task_id, profileId)}
              >
                Verify {d.proof_hash}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
