import { apiRequest } from "./client";

export type ClawStatus = {
  present: boolean;
  binary_path?: string;
  doctor_ok: boolean;
  message: string;
  active_sessions: number;
  ollama_configured: boolean;
  last_batch?: {
    timestamp?: string;
    business_count?: number;
    elapsed_seconds?: number;
    seconds_per_business?: number;
  };
  sessions: { id: string; path: string; modified: number }[];
};

export type ClawJob = {
  job_id: string;
  kind: string;
  status: "pending" | "running" | "completed" | "failed";
  created_at: string;
  error?: string;
  result?: unknown;
  meta?: Record<string, unknown>;
};

export function fetchClawStatus(): Promise<ClawStatus> {
  return apiRequest<ClawStatus>("/execution/claw/status");
}

export function runClawHealthCheck(): Promise<ClawStatus> {
  return fetchClawStatus();
}

export function clearClawSessions(): Promise<{ cleared: number }> {
  return apiRequest("/execution/claw/sessions/clear", { method: "POST" });
}

export function portClawSkills(): Promise<{ ported: Record<string, string> }> {
  return apiRequest("/execution/claw/skills/port", { method: "POST" });
}

export function fetchClawJob(jobId: string): Promise<ClawJob> {
  return apiRequest<ClawJob>(`/execution/claw/job/${jobId}`);
}

export function startClawDemoBatch(
  profileId: string,
  businesses: string[]
): Promise<{ job_id: string }> {
  return apiRequest("/execution/claw/icp-batch", {
    method: "POST",
    body: JSON.stringify({
      profile_id: profileId,
      businesses,
      batch_size: 10,
    }),
  });
}
