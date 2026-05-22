import { apiRequest } from "./client";

export type KanbanTask = {
  id: string;
  title: string;
  body?: string;
  status: string;
  assignee?: string;
  tenant?: string;
  priority?: number;
  workspace_kind?: string;
  workspace_path?: string;
  created_at?: number;
  started_at?: number;
  completed_at?: number;
  last_heartbeat_at?: number;
  comments?: KanbanComment[];
  events?: KanbanEvent[];
  logs_tail?: string;
};

export type KanbanComment = {
  id: number;
  author: string;
  body: string;
  created_at: number;
};

export type KanbanEvent = {
  id: number;
  kind: string;
  payload?: string;
  created_at: number;
};

export type DispatcherStatus = {
  running: boolean;
  pid?: number;
  uptime_seconds?: number;
  message?: string;
  tasks_claimed_session?: number;
  board?: string;
  heartbeat_running?: number;
  heartbeat_warned?: number;
  heartbeat_escalated?: number;
  heartbeat_check_interval_seconds?: number;
};

const q = (params: Record<string, string | undefined>) => {
  const s = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v) s.set(k, v);
  });
  const qs = s.toString();
  return qs ? `?${qs}` : "";
};

export async function fetchBoards() {
  return apiRequest<{ boards: { slug: string; name?: string }[] }>("/kanban/boards");
}

export async function fetchTasks(opts?: {
  board?: string;
  status?: string;
  assignee?: string;
  tenant?: string;
}) {
  return apiRequest<{ tasks: KanbanTask[] }>(
    `/kanban/tasks${q({
      board: opts?.board,
      status: opts?.status,
      assignee: opts?.assignee,
      tenant: opts?.tenant,
    })}`
  );
}

export async function fetchTask(id: string, board?: string) {
  return apiRequest<KanbanTask>(`/kanban/tasks/${id}${q({ board })}`);
}

export async function createTask(body: Record<string, unknown>) {
  return apiRequest<{ task_id: string }>("/kanban/tasks", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export async function patchTask(id: string, body: Record<string, unknown>) {
  return apiRequest<{ ok: boolean }>(`/kanban/tasks/${id}`, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

export async function assignTask(id: string, assignee: string, board?: string) {
  return apiRequest("/kanban/tasks/" + id + "/assign", {
    method: "POST",
    body: JSON.stringify({ assignee, board }),
  });
}

export async function blockTask(id: string, reason: string, board?: string) {
  return apiRequest("/kanban/tasks/" + id + "/block", {
    method: "POST",
    body: JSON.stringify({ reason, board }),
  });
}

export async function unblockTask(id: string, board?: string) {
  return apiRequest("/kanban/tasks/" + id + "/unblock", {
    method: "POST",
    body: JSON.stringify({ board }),
  });
}

export async function completeTask(
  id: string,
  agentOutput: string,
  profileId: string,
  board?: string
) {
  return apiRequest<{ ok: boolean; approval_id?: string; verdict: Record<string, unknown> }>(
    `/kanban/tasks/${id}/complete`,
    {
      method: "POST",
      body: JSON.stringify({ agent_output: agentOutput, profile_id: profileId, board }),
    }
  );
}

export async function addComment(
  id: string,
  author: string,
  body: string,
  board?: string
) {
  return apiRequest(`/kanban/tasks/${id}/comments`, {
    method: "POST",
    body: JSON.stringify({ author, body, board }),
  });
}

export async function fetchDispatcherStatus() {
  return apiRequest<DispatcherStatus>("/kanban/dispatcher/status");
}

export async function dispatcherTick() {
  return apiRequest<Record<string, unknown>>("/kanban/dispatcher/tick", { method: "POST" });
}

export async function runTemplate(
  template: string,
  profileId: string,
  board?: string,
  extra?: Record<string, string | number>
) {
  return apiRequest<{ task_ids: string[] }>("/kanban/templates/run", {
    method: "POST",
    body: JSON.stringify({ template, profile_id: profileId, board, ...extra }),
  });
}

export async function fetchTemplates() {
  return apiRequest<{ templates: string[] }>("/kanban/templates");
}

export async function triageGoal(goal: string, board?: string, profileId?: string) {
  return apiRequest("/kanban/rituals/triage", {
    method: "POST",
    body: JSON.stringify({ goal, board, profile_id: profileId }),
  });
}

export async function orchestrateGoal(
  goal: string,
  profileId?: string,
  board?: string,
  connectorData?: Record<string, unknown>
) {
  return apiRequest<{
    ok: boolean;
    task_ids?: string[];
    swarm_job_id?: string;
    message?: string;
    profile_id?: string;
  }>("/kanban/orchestrate", {
    method: "POST",
    body: JSON.stringify({
      goal,
      profile_id: profileId,
      board,
      connector_data: connectorData,
    }),
  });
}

export async function syncObsidian(board?: string) {
  return apiRequest("/kanban/obsidian/sync", {
    method: "POST",
    body: JSON.stringify({}),
    headers: board ? { "X-Board": board } : undefined,
  });
}

export async function obsidianStatus() {
  return apiRequest<{ running: boolean; vault?: string; kanban_path?: string }>(
    "/kanban/obsidian/status"
  );
}

export function subscribeKanbanStream(
  onEvent: (ev: { type: string; payload: Record<string, unknown> }) => void
): () => void {
  const es = new EventSource("http://127.0.0.1:8742/kanban/stream");
  es.onmessage = (msg) => {
    try {
      const data = JSON.parse(msg.data) as {
        type: string;
        payload: Record<string, unknown>;
      };
      onEvent(data);
    } catch {
      /* ignore */
    }
  };
  return () => es.close();
}
