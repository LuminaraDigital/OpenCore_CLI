import { apiRequest } from "./client";

export type DriftStatus = {
  employee_name: string;
  drift_type: "declining" | "improving" | "inconsistent" | "stable";
  magnitude: number;
  avg_qa_score: number;
  quality_score: number;
  trigger_actions: string[];
};

export type QAFinding = {
  task_id: string;
  employee_name: string;
  task_type: string;
  qa_score: number;
  finding: string;
  recommended_action: string;
  created_at?: string;
};

export type SoulUpdate = {
  at: string;
  employee_name: string;
  task_id: string;
  kind: string;
  snippet: string;
};

const EMPLOYEES = [
  "lead-gen-specialist",
  "sales-coach",
  "seo-specialist",
  "ads-manager",
  "analytics-analyst",
  "content-strategist",
  "marketing-manager",
];

export { EMPLOYEES };

export async function fetchDriftGrid() {
  return apiRequest<{ employees: DriftStatus[] }>("/qa/drift");
}

export async function fetchDriftDetail(employeeName: string) {
  return apiRequest<{
    employee_name: string;
    recent_scores: number[];
    drift: DriftStatus;
    quality_score: number;
  }>(`/qa/drift/${encodeURIComponent(employeeName)}`);
}

export async function fetchRecentFindings(limit = 25) {
  return apiRequest<{ findings: QAFinding[] }>(`/qa/findings/recent?limit=${limit}`);
}

export async function fetchQualityTrend(days: number) {
  return apiRequest<{ days: number; series: Record<string, string | number>[] }>(
    `/qa/trend?days=${days}`,
  );
}

export async function fetchAuditHistory(limit = 10) {
  return apiRequest<{ history: Record<string, unknown>[] }>(
    `/qa/audit/history?limit=${limit}`,
  );
}

export async function runQaAudit() {
  return apiRequest<Record<string, unknown>>("/qa/audit/run", { method: "POST" });
}

export async function applySoulUpdate(
  employeeName: string,
  taskId: string,
  finding: string,
  antiPattern = false,
) {
  return apiRequest<{ ok: boolean }>(`/qa/soul/${encodeURIComponent(employeeName)}/apply`, {
    method: "POST",
    body: JSON.stringify({ task_id: taskId, finding, anti_pattern: antiPattern }),
  });
}

export async function recordOutcome(
  taskId: string,
  outcomeType: string,
  data: Record<string, unknown>,
) {
  return apiRequest(`/qa/outcome/${taskId}`, {
    method: "POST",
    body: JSON.stringify({ outcome_type: outcomeType, data }),
  });
}

export function qaExportUrl(days: number) {
  return `http://127.0.0.1:8742/qa/export.csv?days=${days}`;
}
