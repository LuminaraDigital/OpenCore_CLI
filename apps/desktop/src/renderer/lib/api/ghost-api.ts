import { apiRequest } from "./client";

export type GhostStatus = {
  ghost_cli_installed: boolean;
  ghost_cli_kind?: "ghost.build" | "ghost-cms-conflict" | "missing" | string;
  ghost_cli_path?: string;
  ghost_cms_conflict_path?: string | null;
  ghost_version?: Record<string, unknown>;
  authenticated: boolean;
  error?: string | null;
  install_hint: string;
  install_hint_env?: string;
  login_hint: string;
  registry: {
    main_database: string;
    last_fork?: string | null;
    forks?: Array<{ name: string; source: string; created_at: string }>;
  };
  luminara_database_backend: "sqlite" | "postgres" | string;
  luminara_database_url_masked: string;
  docs_url: string;
};

export async function fetchGhostStatus(): Promise<GhostStatus> {
  return apiRequest<GhostStatus>("/ghost/status");
}

export async function fetchGhostDatabases(): Promise<{
  databases: Array<Record<string, unknown>>;
  registry: GhostStatus["registry"];
}> {
  return apiRequest("/ghost/databases");
}

export async function ghostCreateMain(name?: string) {
  return apiRequest<{
    main_database: string;
    created: boolean;
    env_line: string;
    connection_url_masked: string;
    next_steps: string[];
  }>("/ghost/create-main", {
    method: "POST",
    body: JSON.stringify({ name: name ?? null }),
  });
}

export async function ghostFork(opts?: { source?: string; name?: string }) {
  return apiRequest<{
    source: string;
    fork_name: string;
    env_line: string;
    connection_url_masked: string;
    hint: string;
  }>("/ghost/fork", {
    method: "POST",
    body: JSON.stringify(opts ?? {}),
  });
}

export async function ghostWriteSnippet(name: string) {
  return apiRequest<{ snippet_path: string; env_line: string; note: string }>(
    `/ghost/connect/${encodeURIComponent(name)}/snippet`,
    { method: "POST" }
  );
}

export async function ghostDelete(name: string) {
  return apiRequest<{ deleted: string }>("/ghost/delete", {
    method: "POST",
    body: JSON.stringify({ name, confirm: true }),
  });
}
