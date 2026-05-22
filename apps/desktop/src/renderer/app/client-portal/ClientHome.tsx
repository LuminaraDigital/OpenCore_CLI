import { useCallback, useEffect, useState } from "react";

import { friendlyError } from "../../lib/api/client";
import { fetchPortalHome, type PortalHome } from "../../lib/api/client-portal-api";
import { apiRequest } from "../../lib/api/client";

type Props = {
  profileId: string;
  onNavigateApprovals?: () => void;
  onAskLuminara?: () => void;
};

export function ClientHome({ profileId, onNavigateApprovals, onAskLuminara }: Props) {
  const [data, setData] = useState<PortalHome | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setData(await fetchPortalHome(profileId));
    } catch (err) {
      setError(friendlyError(err));
    }
  }, [profileId]);

  useEffect(() => {
    void load();
  }, [load]);

  const runQuickAction = async (action: string) => {
    try {
      if (action === "leads") {
        await apiRequest("/kanban/tasks", {
          method: "POST",
          body: JSON.stringify({
            title: "Lead research run",
            body: "Research new leads for my business",
            assignee: "lead-gen-specialist",
            task_type: "lead_gen",
            tenant: profileId,
          }),
        });
      } else if (action === "report") {
        await apiRequest(`/intelligence/run-weekly?profile_id=${encodeURIComponent(profileId)}`, {
          method: "POST",
        });
      }
      await load();
    } catch {
      /* demo/offline — still refresh mock */
      await load();
    }
  };

  if (!data) {
    return <p className="text-[var(--cp-text-muted)]">Loading your dashboard…</p>;
  }

  const m = data.metrics;

  return (
    <div className="space-y-8">
      {error && <p className="text-sm text-red-300">{error}</p>}

      <section>
        <h2 className="font-heading text-xl text-[var(--cp-gold-soft)] mb-4">
          This week at a glance
        </h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { label: "Leads researched", value: m.leads_researched },
            { label: "Emails ready for review", value: m.emails_ready },
            { label: "Opportunities found", value: m.opportunities_found },
            { label: "Actions completed", value: m.actions_completed },
          ].map((card) => (
            <div key={card.label} className="client-portal-metric">
              <p className="client-portal-metric-value">{card.value}</p>
              <p className="client-portal-metric-label">{card.label}</p>
            </div>
          ))}
        </div>
      </section>

      <section>
        <h2 className="font-heading text-lg mb-3">Your team right now</h2>
        <div className="space-y-3">
          {data.active_team.map((agent) => (
            <div
              key={agent.assignee}
              className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[var(--cp-border)] bg-[var(--cp-bg-card)] px-4 py-3"
            >
              <div>
                <p className="font-medium text-[var(--cp-text)]">
                  Your {agent.display_name} is {agent.task_title.toLowerCase()}
                </p>
                <p className="text-xs text-[var(--cp-text-muted)]">{agent.role}</p>
              </div>
              <button type="button" className="client-portal-btn-ghost text-sm">
                View →
              </button>
            </div>
          ))}
        </div>
      </section>

      <section>
        <h2 className="font-heading text-lg mb-3">Recent wins</h2>
        <ul className="space-y-2">
          {data.recent_wins.map((w) => (
            <li
              key={w.id}
              className="flex items-center justify-between rounded-lg border border-[var(--cp-border)] bg-[var(--cp-bg-card)] px-4 py-3 text-sm"
            >
              <span>{w.description} → Sent ✓</span>
              <span className="client-portal-luma-chip text-xs">+{w.luma_earned} LUMA</span>
            </li>
          ))}
        </ul>
      </section>

      <section>
        <h2 className="font-heading text-lg mb-3">Quick actions</h2>
        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            className="client-portal-btn-gold"
            onClick={() => void runQuickAction("leads")}
          >
            Start Lead Research
          </button>
          <button
            type="button"
            className="client-portal-btn-ghost"
            onClick={() => void runQuickAction("report")}
          >
            Run Weekly Report
          </button>
          <button
            type="button"
            className="client-portal-btn-ghost relative"
            onClick={onNavigateApprovals}
          >
            Review Pending Approvals
            {data.pending_approvals > 0 && (
              <span className="ml-2 rounded-full bg-[var(--cp-gold)] px-2 py-0.5 text-xs text-[#1a1208]">
                {data.pending_approvals}
              </span>
            )}
          </button>
          <button type="button" className="client-portal-btn-ghost" onClick={onAskLuminara}>
            Ask Luminara
          </button>
        </div>
      </section>
    </div>
  );
}
