import { useCallback, useEffect, useState } from "react";

import { apiRequest } from "../../lib/api/client";
import { fetchPortalLeads } from "../../lib/api/client-portal-api";

type Lead = {
  id: string;
  business_name: string;
  industry: string;
  location: string;
  fit_score: number;
  status: string;
  email_draft: string | null;
};

const FILTERS = [
  { id: "all", label: "All" },
  { id: "ready", label: "Ready to Contact" },
  { id: "waiting", label: "Waiting for Reply" },
  { id: "booked", label: "Meetings Booked" },
] as const;

function stars(score: number): string {
  const n = Math.min(5, Math.max(1, Math.round(score / 2)));
  return "★".repeat(n) + "☆".repeat(5 - n);
}

function statusLabel(status: string): string {
  const map: Record<string, string> = {
    researched: "Research Done",
    drafted: "Email Drafted",
    sent: "Waiting for Reply",
    replied: "Waiting for Reply",
    meeting_booked: "Call Booked",
    approved: "Email Drafted",
  };
  return map[status] ?? status.replace(/_/g, " ");
}

function matchesFilter(lead: Lead, filter: string): boolean {
  if (filter === "all") return true;
  if (filter === "ready") return lead.status === "drafted" || lead.status === "approved";
  if (filter === "waiting") return lead.status === "sent" || lead.status === "replied";
  if (filter === "booked") return lead.status === "meeting_booked";
  return true;
}

type Props = { profileId: string };

export function ClientLeads({ profileId }: Props) {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [filter, setFilter] = useState<string>("all");

  const load = useCallback(async () => {
    setLeads(await fetchPortalLeads(profileId));
  }, [profileId]);

  useEffect(() => {
    void load();
  }, [load]);

  const booked = leads.filter((l) => l.status === "meeting_booked");
  const filtered = leads.filter((l) => matchesFilter(l, filter));

  const markReplied = async (taskId: string) => {
    try {
      await apiRequest(`/qa/outcome/${taskId}`, {
        method: "POST",
        body: JSON.stringify({
          outcome_type: "email",
          data: { replied: true, meeting_booked: false },
          profile_id: profileId,
        }),
      });
    } catch {
      /* demo */
    }
    await load();
  };

  return (
    <div>
      <h1 className="font-heading text-2xl text-[var(--cp-gold-soft)] mb-2">
        Your Potential Clients
      </h1>
      <p className="text-sm text-[var(--cp-text-muted)] mb-6">
        Businesses your team researched and reached out to on your behalf.
      </p>

      {booked[0] && (
        <div className="client-portal-booking-banner">
          🎉 Meeting Booked with <strong>{booked[0].business_name}</strong>! +500 LUMA earned
        </div>
      )}

      <div className="client-portal-tabs mb-6">
        {FILTERS.map((f) => (
          <button
            key={f.id}
            type="button"
            className={`client-portal-tab ${filter === f.id ? "client-portal-tab--active" : ""}`}
            onClick={() => setFilter(f.id)}
          >
            {f.label}
          </button>
        ))}
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {filtered.map((lead) => (
          <article
            key={lead.id}
            className="rounded-xl border border-[var(--cp-border)] bg-[var(--cp-bg-card)] p-5"
          >
            <h3 className="font-heading text-lg text-[var(--cp-text)]">{lead.business_name}</h3>
            <p className="text-sm text-[var(--cp-text-muted)]">
              {lead.industry} · {lead.location}
            </p>
            <p className="mt-2 text-[var(--cp-gold-soft)]" title="Fit score">
              {stars(lead.fit_score)}
            </p>
            <span className="mt-2 inline-block rounded-full border border-[var(--cp-border)] px-2 py-0.5 text-xs">
              {statusLabel(lead.status)}
            </span>
            <div className="mt-4 flex flex-wrap gap-2">
              {lead.email_draft && (
                <button type="button" className="client-portal-btn-gold text-sm">
                  Review Email
                </button>
              )}
              {(lead.status === "sent" || lead.status === "replied") && (
                <button
                  type="button"
                  className="client-portal-btn-ghost text-sm"
                  onClick={() => void markReplied(lead.id)}
                >
                  Mark as Replied
                </button>
              )}
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
