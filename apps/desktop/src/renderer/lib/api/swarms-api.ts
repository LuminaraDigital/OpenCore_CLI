import { apiFetch } from "./client";

export type SwarmAgentStatus = {
  id: string;
  name: string;
  status: "idle" | "thinking" | "executing" | "done";
};

export type SwarmStatusResponse = {
  mock_mode: boolean;
  active: boolean;
  workflow_type?: string;
  step: string;
  completed: number;
  total: number;
  eta_seconds?: number;
  learnings_count: number;
  agents: SwarmAgentStatus[];
};

export async function fetchSwarmStatus(): Promise<SwarmStatusResponse> {
  return apiFetch<SwarmStatusResponse>("/swarms/status");
}

export async function fetchSwarmLearnings(
  profileId: string,
  limit = 20
): Promise<{ profile_id: string; learnings: Record<string, unknown>[] }> {
  return apiFetch(`/swarms/learnings?profile_id=${encodeURIComponent(profileId)}&limit=${limit}`);
}

export async function triggerSwarmRoute(
  profileId: string,
  task: string
): Promise<{ job_id: string; status: string }> {
  return apiFetch("/swarms/route", {
    method: "POST",
    body: JSON.stringify({ profile_id: profileId, task }),
  });
}
