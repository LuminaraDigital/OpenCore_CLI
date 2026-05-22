import { useCallback, useEffect, useState } from "react";

import { friendlyError } from "../../lib/api/client";
import {
  applySequenceTemplate,
  assignCampaignsByIndustry,
  fetchLeads,
  fetchPipeline,
  fetchSequenceTemplates,
  generateLeadSequence,
  leadMatchesStage,
  recordLeadEngagement,
  scoreLeadReply,
  suppressLead,
  type LeadRow,
  type SequenceTemplate,
} from "../../lib/api/leads-api";
import { EmailHtmlPreview } from "../../components/leads/EmailHtmlPreview";
import { LeadDraftModal } from "./LeadDraftModal";
import { LeadVariantsModal } from "./LeadVariantsModal";
import { CampaignSchedulePreview } from "./CampaignSchedulePreview";
import { OutreachBlacklistPanel } from "./OutreachBlacklistPanel";
import { WorkspaceTables } from "./WorkspaceTables";

const STAGES = [
  "RESEARCHED",
  "DRAFTED",
  "APPROVED",
  "SENT",
  "REPLIED",
  "MEETING",
  "CLOSED",
] as const;

function fitColor(score: number): string {
  if (score >= 8) return "text-[var(--success)]";
  if (score >= 6) return "text-[var(--warning)]";
  return "text-[var(--danger)]";
}

type LeadsTab = "pipeline" | "campaigns" | "tables";

type Props = { profileId: string };

export function Leads({ profileId }: Props) {
  const [leads, setLeads] = useState<LeadRow[]>([]);
  const [pipeline, setPipeline] = useState<Record<string, number>>({});
  const [templates, setTemplates] = useState<SequenceTemplate[]>([]);
  const [activeTab, setActiveTab] = useState<LeadsTab>("pipeline");
  const [filterStage, setFilterStage] = useState<string | null>(null);
  const [selected, setSelected] = useState<LeadRow | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [draftLead, setDraftLead] = useState<LeadRow | null>(null);
  const [variantsLead, setVariantsLead] = useState<LeadRow | null>(null);
  const [replyHint, setReplyHint] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [rows, pipe] = await Promise.all([
        fetchLeads(profileId),
        fetchPipeline(profileId),
      ]);
      const tpl = await fetchSequenceTemplates().catch(() => []);
      setLeads(rows);
      setPipeline(pipe);
      setTemplates(tpl);
    } catch (err) {
      setError(friendlyError(err));
    }
  }, [profileId]);

  useEffect(() => {
    void load();
  }, [load]);

  const filtered = filterStage
    ? leads.filter((l) => leadMatchesStage(l, filterStage))
    : leads;

  const stageCount = (stage: string) => {
    if (stage === "MEETING") return pipeline.MEETING_BOOKED ?? pipeline.meeting_booked ?? 0;
    return pipeline[stage] ?? 0;
  };

  return (
    <div className="flex h-full min-h-0 overflow-hidden">
      <div className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
        <div className="shrink-0 border-b border-[var(--border)] bg-[var(--bg-secondary)] px-6 py-4">
          <div className="mb-3 flex flex-wrap items-center gap-2">
            <button
              type="button"
              className={`rounded-lg px-3 py-1.5 text-sm ${
                activeTab === "pipeline"
                  ? "bg-[var(--gold-dim)] text-[var(--gold-light)]"
                  : "btn-ghost"
              }`}
              onClick={() => setActiveTab("pipeline")}
            >
              Pipeline
            </button>
            <button
              type="button"
              className={`rounded-lg px-3 py-1.5 text-sm ${
                activeTab === "campaigns"
                  ? "bg-[var(--gold-dim)] text-[var(--gold-light)]"
                  : "btn-ghost"
              }`}
              onClick={() => setActiveTab("campaigns")}
            >
              Campaigns
            </button>
            <button
              type="button"
              className={`rounded-lg px-3 py-1.5 text-sm ${
                activeTab === "tables"
                  ? "bg-[var(--gold-dim)] text-[var(--gold-light)]"
                  : "btn-ghost"
              }`}
              onClick={() => setActiveTab("tables")}
            >
              Data tables
            </button>
            <button
              type="button"
              className="btn-ghost text-xs"
              onClick={() => void assignCampaignsByIndustry(profileId).then(() => load())}
            >
              Auto-assign campaigns by industry
            </button>
          </div>
          {activeTab === "pipeline" && (
          <div className="flex flex-wrap items-center gap-2">
            {STAGES.map((stage, i) => (
              <button
                key={stage}
                type="button"
                onClick={() =>
                  setFilterStage(filterStage === stage ? null : stage)
                }
                className={`flex items-center gap-2 rounded-lg px-3 py-2 text-sm transition-colors ${
                  filterStage === stage
                    ? "bg-[var(--gold-dim)] text-[var(--gold-light)]"
                    : "bg-[var(--bg-card)] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]"
                }`}
              >
                <span className="font-heading">{stage}</span>
                <span className="rounded bg-[var(--bg-hover)] px-1.5 text-xs">
                  {stageCount(stage)}
                </span>
                {i < STAGES.length - 1 && (
                  <span className="ml-1 text-[var(--text-muted)]">→</span>
                )}
              </button>
            ))}
          </div>
          )}
        </div>

        {error && (
          <p className="mx-6 mt-4 shrink-0 rounded-lg border border-[var(--danger)]/40 px-4 py-2 text-sm text-red-200">
            {error}
          </p>
        )}

        {activeTab === "tables" ? (
          <WorkspaceTables profileId={profileId} />
        ) : activeTab === "campaigns" ? (
          <div className="min-h-0 flex-1 overflow-y-auto px-6 py-4">
            <p className="mb-4 text-sm text-[var(--text-secondary)]">
              Starter sequences (built-in + YAML in <code className="text-[var(--gold-light)]">sequences/</code>
              ). Assign from the lead panel or auto-assign by industry.
            </p>
            <div className="mb-6 grid gap-4 lg:grid-cols-2">
              <CampaignSchedulePreview profileId={profileId} templates={templates} />
              <OutreachBlacklistPanel />
            </div>
            {templates.length === 0 ? (
              <p className="text-sm text-[var(--text-muted)]">Loading templates…</p>
            ) : (
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {templates.map((t) => (
                  <div
                    key={t.id}
                    className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-4 shadow-[0_8px_24px_rgba(0,0,0,0.35)] transition-shadow hover:border-[var(--gold-dim)] hover:shadow-[0_12px_32px_rgba(201,162,39,0.12)]"
                  >
                    <h3 className="font-heading text-lg text-[var(--gold)]">{t.name}</h3>
                    <p className="mt-1 text-xs text-[var(--text-muted)]">
                      {t.id}
                      {t.source === "yaml" ? " · YAML" : ""}
                    </p>
                    {t.industry_tags?.length > 0 && (
                      <p className="mt-2 text-sm text-[var(--text-secondary)]">
                        {t.industry_tags.join(" · ")}
                      </p>
                    )}
                    {t.description && (
                      <p className="mt-2 text-sm text-[var(--text-secondary)]">{t.description}</p>
                    )}
                    <p className="mt-2 text-xs text-[var(--text-muted)]">
                      {t.steps} steps · {t.warm_steps} warm branch
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        ) : (
        <div className="min-h-0 flex-1 overflow-y-auto overflow-x-auto px-6 py-4">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-[var(--border)] text-xs uppercase text-[var(--text-muted)]">
                <th className="py-2 pr-4">Business</th>
                <th className="py-2 pr-4">Industry</th>
                <th className="py-2 pr-4">Location</th>
                <th className="py-2 pr-4">Fit</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2 pr-4">Last action</th>
                <th className="py-2">Actions</th>
              </tr>
            </thead>
            <tbody>
              {filtered.length === 0 && (
                <tr>
                  <td colSpan={7} className="py-12 text-center text-sm text-[var(--text-muted)]">
                    No leads yet. Research prospects or import from your agent — numbers here are
                    only from real pipeline data.
                  </td>
                </tr>
              )}
              {filtered.map((lead) => (
                <tr
                  key={lead.id}
                  className={`border-b border-[var(--border)]/60 cursor-pointer hover:bg-[var(--bg-hover)] ${
                    selected?.id === lead.id ? "bg-[var(--bg-hover)]" : ""
                  }`}
                  onClick={() => setSelected(lead)}
                >
                  <td className="py-3 pr-4 font-medium text-[var(--text-primary)]">
                    {lead.business_name}
                  </td>
                  <td className="py-3 pr-4 text-[var(--text-secondary)]">{lead.industry}</td>
                  <td className="py-3 pr-4 text-[var(--text-secondary)]">{lead.location}</td>
                  <td className={`py-3 pr-4 font-heading text-lg ${fitColor(lead.fit_score)}`}>
                    {lead.fit_score.toFixed(1)}
                  </td>
                  <td className="py-3 pr-4 capitalize text-[var(--text-secondary)]">
                    {lead.status.replace(/_/g, " ")}
                    {lead.suppressed && (
                      <span className="ml-2 rounded bg-[var(--danger)]/20 px-1.5 text-xs text-red-300">
                        Suppressed
                      </span>
                    )}
                    {lead.warm_branch && !lead.suppressed && (
                      <span className="ml-2 rounded bg-[var(--success)]/20 px-1.5 text-xs text-emerald-300">
                        Warm
                      </span>
                    )}
                  </td>
                  <td className="py-3 pr-4 text-[var(--text-muted)]">{lead.last_action}</td>
                  <td className="py-3" onClick={(e) => e.stopPropagation()}>
                    <div className="flex flex-wrap gap-1">
                      <button type="button" className="btn-ghost text-xs" onClick={() => setSelected(lead)}>
                        View
                      </button>
                      <button
                        type="button"
                        className="btn-ghost text-xs"
                        onClick={() => setDraftLead(lead)}
                      >
                        Draft Email
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        )}
      </div>

      {selected && (
        <aside className="w-96 shrink-0 overflow-y-auto border-l border-[var(--border)] bg-[var(--bg-secondary)] p-5 min-h-0">
          <button
            type="button"
            className="mb-3 text-xs text-[var(--text-muted)]"
            onClick={() => setSelected(null)}
          >
            Close
          </button>
          <h2 className="font-heading text-2xl text-[var(--gold)]">{selected.business_name}</h2>
          <p className="mt-1 text-sm text-[var(--text-secondary)]">
            {selected.website} · {selected.industry} · {selected.location}
          </p>
          <p className={`mt-3 font-heading text-3xl ${fitColor(selected.fit_score)}`}>
            Fit {selected.fit_score.toFixed(1)}/10
          </p>
          {selected.fit_breakdown && (
            <ul className="mt-2 space-y-1 text-xs text-[var(--text-secondary)]">
              {Object.entries(selected.fit_breakdown).map(([k, v]) => (
                <li key={k} className="flex justify-between">
                  <span className="capitalize">{k}</span>
                  <span>{v}/10</span>
                </li>
              ))}
            </ul>
          )}
          {selected.research_notes && (
            <div className="mt-4">
              <h3 className="font-heading text-sm text-[var(--gold)]">Research</h3>
              <p className="mt-1 font-body text-sm text-[var(--text-secondary)]">
                {selected.research_notes}
              </p>
            </div>
          )}
          {selected.email_draft && (
            <>
              <div className="mt-4 rounded-lg border border-[var(--border)] bg-[var(--bg-card)] p-3">
                <h3 className="font-heading text-sm text-[var(--gold)]">Email draft (text)</h3>
                <p className="mt-2 max-h-40 overflow-auto whitespace-pre-wrap font-body text-xs text-[var(--text-secondary)]">
                  {selected.email_draft}
                </p>
              </div>
              <EmailHtmlPreview leadId={selected.id} />
            </>
          )}
          {selected.conversation_score != null && (
            <p className="mt-3 text-sm">
              Conversation score:{" "}
              <span className="text-[var(--gold-light)]">{selected.conversation_score}</span>
            </p>
          )}
          {selected.timeline && (
            <ul className="mt-4 space-y-2 border-l border-[var(--gold-dim)] pl-3">
              {selected.timeline.map((t) => (
                <li key={t.at} className="text-xs">
                  <span className="text-[var(--text-muted)]">{t.at}</span>
                  <br />
                  {t.label}
                </li>
              ))}
            </ul>
          )}
          {selected.campaign_id && (
            <p className="mt-2 text-xs text-[var(--text-muted)]">
              Campaign: {selected.campaign_id}
              {selected.ab_variant ? ` · Variant ${selected.ab_variant}` : ""}
            </p>
          )}
          {templates.length > 0 && (
            <div className="mt-4">
              <h3 className="font-heading text-sm text-[var(--gold)]">Starter sequence</h3>
              <div className="mt-2 flex flex-wrap gap-2">
                {templates.map((t) => (
                  <button
                    key={t.id}
                    type="button"
                    className="btn-ghost text-xs"
                    onClick={() =>
                      void applySequenceTemplate(selected.id, t.id).then(() => load())
                    }
                  >
                    {t.name}
                  </button>
                ))}
              </div>
            </div>
          )}
          <div className="mt-6 flex flex-col gap-2">
            <button
              type="button"
              className="btn-gold text-sm"
              onClick={() => setDraftLead(selected)}
            >
              Draft Email (AI)
            </button>
            <button
              type="button"
              className="btn-ghost text-sm"
              onClick={() => setVariantsLead(selected)}
            >
              3 A/B variants (OBLITERATUS)
            </button>
            <button
              type="button"
              className="btn-ghost text-sm"
              onClick={() =>
                void recordLeadEngagement(selected.id, 1, "open").then(() => load())
              }
            >
              Mark step 1 opened (warm branch)
            </button>
            <button
              type="button"
              className="btn-ghost text-sm"
              onClick={() => void suppressLead(selected.id, "manual").then(() => load())}
            >
              Suppress lead
            </button>
            <button
              type="button"
              className="btn-ghost text-sm"
              onClick={() => {
                const t = window.prompt("Paste the lead's reply (or summary):");
                if (!t?.trim()) return;
                void scoreLeadReply(selected.id, t.trim())
                  .then((s) => {
                    setReplyHint(
                      String(
                        s.recommended_next_action ||
                          s.suggested_response_draft ||
                          "Scored — see Approvals"
                      )
                    );
                    void load();
                  })
                  .catch((err) => setError(friendlyError(err)));
              }}
            >
              Score Reply
            </button>
            <button
              type="button"
              className="btn-ghost text-sm"
              onClick={() =>
                void generateLeadSequence(selected.id)
                  .then(() => load())
                  .catch((err) => setError(friendlyError(err)))
              }
            >
              Generate follow-ups (D3/7/14)
            </button>
            {replyHint && (
              <p className="text-xs text-[var(--gold-light)]">{replyHint}</p>
            )}
          </div>
        </aside>
      )}

      {draftLead && (
        <LeadDraftModal
          lead={draftLead}
          open
          onClose={() => setDraftLead(null)}
          onDone={() => void load()}
        />
      )}
      {variantsLead && (
        <LeadVariantsModal
          lead={variantsLead}
          open
          onClose={() => setVariantsLead(null)}
          onDone={() => void load()}
        />
      )}
    </div>
  );
}
