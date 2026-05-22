import { apiRequest } from "./client";
import { fetchWithFallback } from "./fetch-with-fallback";
import { isDemoEnabled } from "./honest-mode";
import { MOCK_LEADS, MOCK_PIPELINE } from "./mock-data";

export type LeadRow = {
  id: string;
  profile_id: string;
  business_name: string;
  website: string;
  industry: string;
  location: string;
  fit_score: number;
  status: string;
  research_notes: string | null;
  email_draft: string | null;
  conversation_score: number | null;
  last_action: string;
  campaign_id?: string | null;
  sequence_template_id?: string | null;
  suppressed?: boolean;
  suppression_reason?: string | null;
  warm_branch?: boolean;
  ab_variant?: string | null;
  queueable?: boolean;
  fit_breakdown?: Record<string, number>;
  timeline?: Array<{ at: string; label: string }>;
};

export type SequenceTemplate = {
  id: string;
  name: string;
  industry_tags: string[];
  description: string;
  steps: number;
  warm_steps: number;
  source?: string;
  path?: string;
};

export type CampaignPreviewResult = {
  lead_count: number;
  preview_count: number;
  total_scheduled_steps: number;
  previews: Array<{
    lead_id: string;
    business_name: string;
    steps: Array<{ index: number; send_at: string; subject: string }>;
  }>;
};

export type BlacklistState = { emails: string[]; domains: string[] };

export type OutreachRole = {
  id: string;
  name: string;
  default_goal: string;
  tone_hint: string;
  example_messages: string[];
};

export type DraftEmailOptions = {
  email_template_id?: string;
  context?: string;
  outreach_goal?: string;
  outreach_role_id?: string;
  example_messages?: string[];
};

const STAGE_LABELS: Record<string, string> = {
  researched: "RESEARCHED",
  drafted: "DRAFTED",
  approved: "APPROVED",
  sent: "SENT",
  replied: "REPLIED",
  scored: "SCORED",
  meeting_booked: "MEETING_BOOKED",
  closed: "CLOSED",
};

function enrichLead(raw: {
  id: string;
  profile_id: string;
  business_name: string;
  website?: string;
  fit_score: number;
  status: string;
  research_notes?: string | null;
  email_draft?: string | null;
  industry?: string | null;
  location?: string | null;
  campaign_id?: string | null;
  sequence_template_id?: string | null;
  suppressed?: boolean;
  suppression_reason?: string | null;
  warm_branch?: boolean;
  ab_variant?: string | null;
  queueable?: boolean;
}): LeadRow {
  const mock = isDemoEnabled() ? MOCK_LEADS.find((m) => m.id === raw.id) : undefined;
  return {
    id: raw.id,
    profile_id: raw.profile_id,
    business_name: raw.business_name,
    website: raw.website ?? "",
    industry: raw.industry ?? mock?.industry ?? "",
    location: raw.location ?? mock?.location ?? "",
    fit_score: raw.fit_score,
    status: raw.status,
    research_notes: raw.research_notes ?? null,
    email_draft: raw.email_draft ?? null,
    conversation_score: mock?.conversation_score ?? null,
    last_action: mock?.last_action ?? statusLabel(raw.status),
    campaign_id: raw.campaign_id ?? null,
    sequence_template_id: raw.sequence_template_id ?? null,
    suppressed: raw.suppressed ?? false,
    suppression_reason: raw.suppression_reason ?? null,
    warm_branch: raw.warm_branch ?? false,
    ab_variant: raw.ab_variant ?? null,
    queueable: raw.queueable ?? true,
    fit_breakdown: mock?.fit_breakdown,
    timeline: mock?.timeline,
  };
}

function statusLabel(status: string): string {
  const s = status.replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export async function fetchLeads(profileId: string): Promise<LeadRow[]> {
  return fetchWithFallback(
    async () => {
      const res = await apiRequest<{ leads: Array<Parameters<typeof enrichLead>[0]> }>(
        `/leads?profile_id=${encodeURIComponent(profileId)}`
      );
      return (res.leads ?? []).map(enrichLead);
    },
    isDemoEnabled() ? MOCK_LEADS : []
  );
}

export async function fetchPipeline(profileId: string): Promise<Record<string, number>> {
  return fetchWithFallback(
    async () => {
      const res = await apiRequest<{ pipeline: Record<string, number> }>(
        `/leads/pipeline?profile_id=${encodeURIComponent(profileId)}`
      );
      return res.pipeline ?? {};
    },
    isDemoEnabled() ? MOCK_PIPELINE : {}
  );
}

export function stageKeyForFilter(stage: string): string {
  return stage.toLowerCase().replace(/ /g, "_");
}

export function leadMatchesStage(lead: LeadRow, stage: string): boolean {
  const key = stageKeyForFilter(stage);
  const status = lead.status.toLowerCase();
  if (key === "meeting") return status === "meeting_booked";
  return status === key || STAGE_LABELS[status] === stage;
}

export async function updateLeadStatus(
  leadId: string,
  status: string,
  notes?: string
): Promise<void> {
  await apiRequest(`/leads/${leadId}/update-status`, {
    method: "POST",
    body: JSON.stringify({ status, notes }),
  });
}

export async function fetchSequenceTemplates(): Promise<SequenceTemplate[]> {
  const res = await apiRequest<{ templates: SequenceTemplate[] }>("/leads/sequences/templates");
  return res.templates ?? [];
}

export async function applySequenceTemplate(
  leadId: string,
  templateId: string
): Promise<void> {
  await apiRequest(`/leads/${leadId}/apply-template`, {
    method: "POST",
    body: JSON.stringify({ template_id: templateId }),
  });
}

export async function recordLeadEngagement(
  leadId: string,
  stepIndex: number,
  eventType: "open" | "click" | "reply" | "bounce" | "unsubscribe" | "sent"
): Promise<void> {
  await apiRequest(`/leads/${leadId}/engagement`, {
    method: "POST",
    body: JSON.stringify({ step_index: stepIndex, event_type: eventType }),
  });
}

export async function suppressLead(
  leadId: string,
  reason: "bounce" | "unsubscribe" | "manual" | "complaint" = "manual"
): Promise<void> {
  await apiRequest(`/leads/${leadId}/suppress`, {
    method: "POST",
    body: JSON.stringify({ reason }),
  });
}

export async function assignCampaignsByIndustry(profileId: string): Promise<void> {
  await apiRequest("/leads/campaigns/assign-by-industry", {
    method: "POST",
    body: JSON.stringify({ profile_id: profileId }),
  });
}

export async function fetchOutreachRoles(): Promise<OutreachRole[]> {
  const res = await apiRequest<{ roles: OutreachRole[] }>("/leads/outreach/roles");
  return res.roles ?? [];
}

export type EmailVariant = {
  angle: string;
  label: string;
  subject_variants: string[];
  hook_observation?: string;
  body_markdown: string;
  cta?: string;
  social_proof?: string;
  markdown: string;
};

export async function draftLeadEmail(leadId: string, opts: DraftEmailOptions = {}): Promise<void> {
  await apiRequest(`/leads/${leadId}/draft-email`, {
    method: "POST",
    body: JSON.stringify(opts),
  });
}

export async function draftLeadVariants(
  leadId: string,
  opts: DraftEmailOptions = {}
): Promise<{
  lead_id: string;
  variants: EmailVariant[];
  research?: Record<string, unknown> | null;
  tavily_configured?: boolean;
}> {
  return apiRequest(`/leads/${leadId}/personalise-email-variants`, {
    method: "POST",
    body: JSON.stringify(opts),
  });
}

export async function applyEmailVariant(
  leadId: string,
  body: { angle: string; markdown: string; subject_variants?: string[] }
): Promise<{ approval_id: string }> {
  return apiRequest(`/leads/${leadId}/apply-email-variant`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export async function scoreLeadReply(
  leadId: string,
  transcript: string
): Promise<Record<string, unknown>> {
  return apiRequest(`/leads/${leadId}/score-conversation`, {
    method: "POST",
    body: JSON.stringify({ transcript }),
  });
}

export async function generateLeadSequence(leadId: string): Promise<Record<string, unknown>> {
  return apiRequest(`/leads/${leadId}/generate-sequence`, {
    method: "POST",
    body: JSON.stringify({ sequence_length: 4 }),
  });
}

export async function bulkApplyTemplate(
  profileId: string,
  templateId: string,
  leadIds?: string[]
): Promise<{ applied: number; lead_ids: string[] }> {
  return apiRequest("/leads/sequences/bulk-apply", {
    method: "POST",
    body: JSON.stringify({
      profile_id: profileId,
      template_id: templateId,
      lead_ids: leadIds,
    }),
  });
}

export async function segmentLeads(
  profileId: string,
  opts: {
    industry?: string;
    min_fit?: number;
    warm_only?: boolean;
  } = {}
): Promise<{ count: number; leads: LeadRow[] }> {
  return apiRequest("/leads/segment", {
    method: "POST",
    body: JSON.stringify({ profile_id: profileId, ...opts }),
  });
}

export async function fetchCampaignAnalytics(profileId: string): Promise<Record<string, unknown>> {
  return apiRequest(`/leads/campaigns/analytics?profile_id=${encodeURIComponent(profileId)}`);
}

export type DraftDeliverability = {
  score: number;
  grade: string;
  issues: Array<{ hint: string; penalty: number }>;
  ready_to_send: boolean;
  word_count: number;
};

export async function checkLeadDraft(leadId: string): Promise<DraftDeliverability> {
  return apiRequest(`/leads/${leadId}/check-draft`, { method: "POST" });
}

export type EmailTemplateInfo = {
  id: string;
  name: string;
  description: string;
};

export async function fetchEmailTemplates(): Promise<EmailTemplateInfo[]> {
  const res = await apiRequest<{ templates: EmailTemplateInfo[] }>("/leads/email-templates");
  return res.templates ?? [];
}

export async function fetchEmailHtmlPreview(
  leadId: string,
  templateId?: string
): Promise<{ html: string; subject?: string; email_template_id?: string }> {
  const q = templateId ? `?template_id=${encodeURIComponent(templateId)}` : "";
  return apiRequest(`/leads/${leadId}/email-html${q}`);
}

export async function setLeadEmailTemplate(leadId: string, templateId: string) {
  return apiRequest<{ html: string; subject?: string; email_template_id: string }>(
    `/leads/${leadId}/email-template`,
    {
      method: "POST",
      body: JSON.stringify({ template_id: templateId }),
    }
  );
}

export async function fetchCampaignPreview(
  profileId: string,
  templateId: string,
  maxLeads = 10
): Promise<CampaignPreviewResult> {
  return apiRequest("/leads/campaigns/preview", {
    method: "POST",
    body: JSON.stringify({
      profile_id: profileId,
      template_id: templateId,
      max_leads: maxLeads,
    }),
  });
}

export async function fetchOutreachBlacklist(): Promise<BlacklistState> {
  return apiRequest("/leads/blacklist");
}

export async function addOutreachBlacklist(opts: {
  email?: string;
  domain?: string;
}): Promise<BlacklistState> {
  return apiRequest("/leads/blacklist", {
    method: "POST",
    body: JSON.stringify(opts),
  });
}

export async function removeOutreachBlacklist(opts: {
  email?: string;
  domain?: string;
}): Promise<BlacklistState> {
  const q = new URLSearchParams();
  if (opts.email) q.set("email", opts.email);
  if (opts.domain) q.set("domain", opts.domain);
  return apiRequest(`/leads/blacklist?${q.toString()}`, { method: "DELETE" });
}

export async function fetchListQualityScorecard(
  profileId: string,
  minFit = 6
): Promise<{
  count: number;
  bulk_ready_count: number;
  average_score_pct: number;
  recommendation: string;
}> {
  return apiRequest(
    `/leads/quality-scorecard?profile_id=${encodeURIComponent(profileId)}&min_fit=${minFit}`
  );
}
