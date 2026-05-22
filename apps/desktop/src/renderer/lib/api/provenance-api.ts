import { apiRequest } from "./client";

export type ProvenanceRecord = {
  record_id: string;
  entity_id: string;
  chain_position: number;
  record_type: string;
  payload_hash: string;
  payload: Record<string, unknown>;
  previous_hash: string;
  record_hash: string;
  created_at: string;
};

export type ChainVerification = {
  valid: boolean;
  records_verified: number;
  first_tampered_position?: number | null;
  message: string;
};

export async function fetchProvenanceChain(
  profileId: string,
  limit = 50,
  offset = 0,
) {
  return apiRequest<{
    entity_id: string;
    total: number;
    records: ProvenanceRecord[];
  }>(`/provenance/chain/${encodeURIComponent(profileId)}?limit=${limit}&offset=${offset}`);
}

export async function verifyProvenanceChain(profileId: string) {
  return apiRequest<ChainVerification>(
    `/provenance/verify/${encodeURIComponent(profileId)}`,
  );
}

export async function fetchTaskProof(taskId: string, profileId?: string) {
  const q = profileId ? `?profile_id=${encodeURIComponent(profileId)}` : "";
  return apiRequest<{
    task_id: string;
    entity_id: string;
    records: ProvenanceRecord[];
    verification: ChainVerification;
    proof_hash: string;
  }>(`/provenance/proof/${encodeURIComponent(taskId)}${q}`);
}

export async function generateProvenanceReport(
  profileId: string,
  startDate: string,
  endDate: string,
) {
  return apiRequest<Record<string, unknown>>(
    `/provenance/report/${encodeURIComponent(profileId)}`,
    {
      method: "POST",
      body: JSON.stringify({ start_date: startDate, end_date: endDate }),
    },
  );
}

export function provenanceReportDownloadUrl(profileId: string) {
  return `http://127.0.0.1:8742/provenance/report/${encodeURIComponent(profileId)}/latest/download`;
}

export function recordTypeLabel(t: string): string {
  const map: Record<string, string> = {
    task_created: "Task created",
    task_completed: "Task completed",
    validation_verdict: "Validation",
    credit_awarded: "LUMA credits",
    approval_resolved: "Approval",
    qa_finding: "QA finding",
  };
  return map[t] || t;
}

export function recordIcon(t: string): string {
  const map: Record<string, string> = {
    task_created: "📋",
    task_completed: "✓",
    validation_verdict: "🛡",
    credit_awarded: "◎",
    approval_resolved: "✔",
    qa_finding: "🔍",
  };
  return map[t] || "•";
}
