import { apiRequest } from "./client";

export type ApprovalItem = {
  id: string;
  type: string;
  title: string;
  description: string;
  status: string;
  profile_id?: string | null;
  risk_level: "LOW" | "MEDIUM" | "HIGH";
  payload_preview: Record<string, unknown>;
  body_preview: string;
  created_at: string | null;
  resolved_at?: string | null;
  resolved_by?: string | null;
  note?: string | null;
};

export type BudgetEmployee = {
  name: string;
  role: string;
  budget_usd_month: number;
  spent_usd: number;
  remaining_usd: number;
  utilization_pct: number;
  warning: boolean;
};

export async function fetchPendingApprovals(profileId?: string) {
  const q = profileId ? `?profile_id=${encodeURIComponent(profileId)}&status=pending` : "?status=pending";
  return apiRequest<{ approvals: ApprovalItem[] }>(`/approvals${q}`);
}

export async function fetchApprovalHistory(profileId?: string) {
  const q = profileId ? `?profile_id=${encodeURIComponent(profileId)}` : "";
  return apiRequest<{ history: ApprovalItem[] }>(`/approvals/history${q}`);
}

export async function approveItem(id: string) {
  return apiRequest<{ success: boolean; approval: ApprovalItem }>(`/approvals/${id}/approve`, {
    method: "POST",
  });
}

export async function rejectItem(id: string, reason: string) {
  return apiRequest<{ success: boolean }>(`/approvals/${id}/reject`, {
    method: "POST",
    body: JSON.stringify({ reason }),
  });
}

export async function editAndApprove(id: string, payload: Record<string, unknown>, note?: string) {
  return apiRequest<{ success: boolean }>(`/approvals/${id}/edit`, {
    method: "POST",
    body: JSON.stringify({ payload, note }),
  });
}

export async function approveAllSafe(profileId?: string) {
  const q = profileId ? `?profile_id=${encodeURIComponent(profileId)}` : "";
  return apiRequest<{ approved_count: number }>(`/approvals/approve-all-safe${q}`, {
    method: "POST",
  });
}

export async function fetchBudgetSummary() {
  return apiRequest<{ month: string; employees: BudgetEmployee[] }>("/approvals/budget-summary");
}
