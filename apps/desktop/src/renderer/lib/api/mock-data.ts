/**
 * Demo-only fixtures — used only when VITE_LUMINARA_DEMO=1 (see honest-mode.ts).
 * Default install shows empty states and real API counts.
 */

import type { ApprovalItem } from "./approvals-api";

export const MOCK_PROFILE_ID = "default";

export const MOCK_EMPLOYEES = [
  { name: "Aria", role: "SEO", online: true },
  { name: "Max", role: "Ads", online: true },
  { name: "Nova", role: "Content", online: false },
];

export const MOCK_ACTION_QUEUE = [
  {
    id: "act-1",
    type: "ads",
    title: "Pause 3 zero-conversion keywords",
    description: "Wasted spend on branded competitors with no conversions in 30 days.",
    estimated_impact: "Save ~$180/month",
    effort: "Quick Win" as const,
    draft_available: true,
    impact_score: 92,
    status: "open",
  },
  {
    id: "act-2",
    type: "seo",
    title: "Refresh meta titles on top 5 pages",
    description: "Queries ranking 4–10 with high impressions but CTR below benchmark.",
    estimated_impact: "+12% organic clicks",
    effort: "Quick Win" as const,
    draft_available: true,
    impact_score: 78,
    status: "open",
  },
  {
    id: "act-3",
    type: "content",
    title: "Publish FAQ block for service pages",
    description: "Capture PAA and AI-overview snippets for high-intent queries.",
    estimated_impact: "Visibility lift",
    effort: "Moderate" as const,
    draft_available: false,
    impact_score: 65,
    status: "open",
  },
  {
    id: "act-4",
    type: "leads",
    title: "Approve 4 personalised outreach drafts",
    description: "High-fit leads researched this week — drafts ready for review.",
    estimated_impact: "4 meetings potential",
    effort: "Quick Win" as const,
    draft_available: true,
    impact_score: 70,
    status: "open",
  },
];

export const MOCK_APPROVALS: ApprovalItem[] = [
  {
    id: "ap-1",
    type: "email_send",
    title: "Send outreach — Harbour Dental",
    description: "Personalised cold email, low risk",
    status: "pending",
    risk_level: "LOW",
    payload_preview: {},
    body_preview: "Hi Sarah — noticed your new patient offer page…",
    created_at: new Date().toISOString(),
  },
  {
    id: "ap-2",
    type: "ads_change",
    title: "Pause keyword: cheap implants",
    description: "$340 spend, 0 conversions (30d)",
    status: "pending",
    risk_level: "LOW",
    payload_preview: {},
    body_preview: "Pause keyword in Campaign: Brand Search",
    created_at: new Date().toISOString(),
  },
  {
    id: "ap-3",
    type: "generate_report",
    title: "Weekly intelligence report",
    description: "Publish report to client workspace",
    status: "pending",
    risk_level: "MEDIUM",
    payload_preview: {},
    body_preview: "Weekly report ready for review",
    created_at: new Date().toISOString(),
  },
];

export const MOCK_REPORT_MD = `# Weekly Marketing Intelligence

**Week ending:** Monday · Acme Growth Co.

## Executive summary

Organic sessions are down **21.9%** week-on-week following the May core update. Paid spend efficiency improved after pausing two waste keywords. Email open rates held steady at **34%**.

## Anomalies

> **Traffic:** Google organic dropped sharply post–May 12 core update. Landing pages on /services lost the most sessions.

## Quick wins

- Refresh meta titles on pages ranking positions 4–10 (high impressions, low CTR)
- Approve 4 lead outreach drafts — all scored 8+ fit
- Pause 3 Ads keywords with >$30 spend and zero conversions

## Action queue

1. **Pause waste keywords** — Save ~$180/month · Quick Win
2. **Meta title refresh** — +12% organic clicks · Quick Win
3. **FAQ schema on services** — AEO visibility · Moderate
`;

export const MOCK_REPORT_HISTORY = [
  {
    id: "rpt-1",
    profile_id: MOCK_PROFILE_ID,
    report_type: "weekly_intel",
    created_at: new Date().toISOString(),
    summary: "Organic -22% WoW; 3 ads keywords flagged for waste",
  },
  {
    id: "rpt-2",
    profile_id: MOCK_PROFILE_ID,
    report_type: "weekly_intel",
    created_at: new Date(Date.now() - 7 * 86400000).toISOString(),
    summary: "Email campaign outperformed; 2 new meeting-booked leads",
  },
];

export const MOCK_LEADS = [
  {
    id: "lead-1",
    profile_id: MOCK_PROFILE_ID,
    business_name: "Harbour Dental Studio",
    website: "https://harbourdental.example",
    industry: "Healthcare",
    location: "Sydney, AU",
    fit_score: 9.2,
    status: "drafted",
    research_notes:
      "Growing practice, runs Google Ads, weak FAQ content. ICP match: local service, $2k+ ad spend signals.",
    email_draft:
      "Hi team — I noticed your new patient page ranks well but the meta title could capture more clinic-intent searches…",
    conversation_score: null as number | null,
    last_action: "Email drafted",
    fit_breakdown: { icp: 9, budget: 8, timing: 9, competition: 10 },
    timeline: [
      { at: "Mon 9:00", label: "ICP research completed" },
      { at: "Mon 11:30", label: "Email draft generated" },
    ],
  },
  {
    id: "lead-2",
    profile_id: MOCK_PROFILE_ID,
    business_name: "Northside Legal Partners",
    website: "https://northsidelegal.example",
    industry: "Legal",
    location: "Melbourne, AU",
    fit_score: 7.8,
    status: "replied",
    research_notes: "Mid-size firm, content blog inactive 90 days.",
    email_draft: null,
    conversation_score: 72,
    last_action: "Reply scored",
    fit_breakdown: { icp: 8, budget: 7, timing: 7, competition: 9 },
    timeline: [
      { at: "Fri 14:00", label: "Outreach sent" },
      { at: "Mon 8:15", label: "Reply received — warm interest" },
    ],
  },
  {
    id: "lead-3",
    profile_id: MOCK_PROFILE_ID,
    business_name: "Coastal HVAC",
    website: "https://coastalhvac.example",
    industry: "Trades",
    location: "Brisbane, AU",
    fit_score: 8.5,
    status: "researched",
    research_notes: "Seasonal demand spike; no dedicated landing page for emergency calls.",
    email_draft: null,
    conversation_score: null,
    last_action: "Research complete",
    fit_breakdown: { icp: 9, budget: 8, timing: 8, competition: 9 },
    timeline: [{ at: "Today 7:00", label: "Batch research imported" }],
  },
];

export const MOCK_PIPELINE: Record<string, number> = {
  RESEARCHED: 12,
  DRAFTED: 8,
  APPROVED: 5,
  SENT: 14,
  REPLIED: 6,
  SCORED: 4,
  MEETING_BOOKED: 2,
  CLOSED: 3,
};

export const MOCK_CONNECTORS = [
  {
    connector: "ga4",
    name: "Google Analytics 4",
    auth_status: "demo",
    last_sync: new Date(Date.now() - 2 * 3600000).toISOString(),
    using_fixture: true,
  },
  {
    connector: "google_ads",
    name: "Google Ads",
    auth_status: "connected",
    last_sync: new Date(Date.now() - 2 * 3600000).toISOString(),
    using_fixture: false,
  },
  {
    connector: "gsc",
    name: "Search Console",
    auth_status: "demo",
    last_sync: new Date(Date.now() - 2 * 3600000).toISOString(),
    using_fixture: true,
  },
  {
    connector: "gmail",
    name: "Gmail",
    auth_status: "disconnected",
    last_sync: null,
    using_fixture: false,
  },
  {
    connector: "email",
    name: "Mailchimp",
    auth_status: "disconnected",
    last_sync: null as string | null,
    using_fixture: false,
  },
];

export const MOCK_CONNECTOR_DATA: Record<string, Record<string, unknown>> = {
  ga4: {
    sessions: { current: 4280, wow_change: -21.9 },
    top_landing_pages: 3,
  },
  google_ads: {
    spend_aud: { current: 2840 },
    wasted_keywords: 3,
  },
  gsc: {
    opportunity_queries: 8,
    impressions_total: { current: 124000 },
  },
  email: { campaigns: 10, avg_open_rate: 0.34 },
};
