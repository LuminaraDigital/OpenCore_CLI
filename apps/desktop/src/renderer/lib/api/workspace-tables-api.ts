import { apiRequest } from "./client";

export type WorkspaceTableMeta = {
  id: string;
  name: string;
  description: string;
  columns: string[];
};

export type WorkspaceTableResult = {
  table_id: string;
  name: string;
  columns: string[];
  rows: Record<string, unknown>[];
  row_count: number;
  source: string;
};

export async function listWorkspaceTables(): Promise<WorkspaceTableMeta[]> {
  const res = await apiRequest<{ tables: WorkspaceTableMeta[] }>("/workspace/tables");
  return res.tables ?? [];
}

export async function fetchWorkspaceTable(
  tableId: string,
  profileId: string,
  limit = 500
): Promise<WorkspaceTableResult> {
  return apiRequest<WorkspaceTableResult>(
    `/workspace/tables/${encodeURIComponent(tableId)}?profile_id=${encodeURIComponent(profileId)}&limit=${limit}`
  );
}
