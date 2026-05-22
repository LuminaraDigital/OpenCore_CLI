import { apiRequest } from "./client";
import { fetchWithFallback } from "./fetch-with-fallback";
import { isDemoEnabled } from "./honest-mode";
import {
  MOCK_ACTION_QUEUE,
  MOCK_APPROVALS,
  MOCK_PIPELINE,
  MOCK_REPORT_MD,
} from "./mock-data";
import { fetchPendingApprovals } from "./approvals-api";

export type ActionQueueItem = {
  id: string;
  type: string;
  title: string;
  description: string;
  estimated_impact: string;
  effort: "Quick Win" | "Moderate" | "Project";
  draft_available: boolean;
  impact_score: number;
  status: string;
};

export type DashboardSummary = {
  reportStatus: "ready" | "generating" | "due";
  reportLastAt: string | null;
  reportBullets: string[];
  actionCount: number;
  topAction: ActionQueueItem | null;
  approvalCount: number;
  leadsReady: number;
  pipeline: Record<string, number>;
};

const EMPTY_PIPELINE: Record<string, number> = {};

function mapApiAction(raw: {
  id: string;
  type: string;
  title: string;
  description: string;
  impact_score: number;
}): ActionQueueItem {
  const score = raw.impact_score ?? 50;
  let effort: ActionQueueItem["effort"] = "Moderate";
  if (score >= 80) effort = "Quick Win";
  if (score < 50) effort = "Project";
  const impact =
    raw.type === "ads"
      ? `Priority score ${score}`
      : score >= 75
        ? "High impact"
        : "Medium impact";
  return {
    id: raw.id,
    type: raw.type,
    title: raw.title,
    description: raw.description,
    estimated_impact: impact,
    effort,
    draft_available: score >= 70,
    impact_score: score,
    status: "open",
  };
}

function extractBullets(md: string): string[] {
  const lines = md.split("\n");
  const bullets: string[] = [];
  for (const line of lines) {
    const t = line.trim();
    if (t.startsWith("- ") || t.startsWith("* ")) {
      bullets.push(t.replace(/^[-*]\s+/, "").replace(/\*\*/g, ""));
    }
    if (bullets.length >= 4) break;
  }
  return bullets;
}

export async function fetchActionQueue(profileId: string): Promise<ActionQueueItem[]> {
  return fetchWithFallback(
    async () => {
      const res = await apiRequest<{
        items: Array<{
          id: string;
          type: string;
          title: string;
          description: string;
          impact_score: number;
        }>;
      }>(`/intelligence/action-queue?profile_id=${encodeURIComponent(profileId)}`);
      const mapped = (res.items ?? []).map(mapApiAction);
      if (mapped.length) return mapped;
      return isDemoEnabled() ? MOCK_ACTION_QUEUE : [];
    },
    isDemoEnabled() ? MOCK_ACTION_QUEUE : []
  );
}

export async function fetchDashboardSummary(profileId: string): Promise<DashboardSummary> {
  const emptyApprovals = { approvals: [] as typeof MOCK_APPROVALS };
  const emptyReport = { content_md: "", created_at: null as string | null };
  const emptyPipeline = { pipeline: EMPTY_PIPELINE };

  const [actions, approvalsRes, reportRes, pipelineRes] = await Promise.all([
    fetchActionQueue(profileId),
    fetchWithFallback(
      () => fetchPendingApprovals(profileId),
      isDemoEnabled() ? { approvals: MOCK_APPROVALS } : emptyApprovals
    ),
    fetchWithFallback(
      async () =>
        apiRequest<{ content_md: string; created_at: string }>(
          `/intelligence/latest-report?profile_id=${encodeURIComponent(profileId)}`
        ),
      isDemoEnabled()
        ? { content_md: MOCK_REPORT_MD, created_at: new Date().toISOString() }
        : emptyReport
    ),
    fetchWithFallback(
      async () =>
        apiRequest<{ pipeline: Record<string, number> }>(
          `/leads/pipeline?profile_id=${encodeURIComponent(profileId)}`
        ),
      isDemoEnabled() ? { pipeline: MOCK_PIPELINE } : emptyPipeline
    ),
  ]);

  const approvals = approvalsRes.approvals ?? [];
  const pipeline = pipelineRes.pipeline ?? EMPTY_PIPELINE;
  const drafted = pipeline.DRAFTED ?? pipeline.drafted ?? 0;
  const approved = pipeline.APPROVED ?? pipeline.approved ?? 0;
  const leadsReady = drafted + approved;
  const md = reportRes.content_md ?? "";

  const sorted = [...actions].sort((a, b) => b.impact_score - a.impact_score);

  return {
    reportStatus: md.trim() ? "ready" : "due",
    reportLastAt: reportRes.created_at ?? null,
    reportBullets: extractBullets(md),
    actionCount: actions.length,
    topAction: sorted[0] ?? null,
    approvalCount: approvals.length,
    leadsReady,
    pipeline,
  };
}
