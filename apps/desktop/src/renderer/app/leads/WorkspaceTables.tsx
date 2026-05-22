import { useCallback, useEffect, useState } from "react";

import { friendlyError } from "../../lib/api/client";
import {
  fetchWorkspaceTable,
  listWorkspaceTables,
  type WorkspaceTableMeta,
  type WorkspaceTableResult,
} from "../../lib/api/workspace-tables-api";

type Props = { profileId: string };

export function WorkspaceTables({ profileId }: Props) {
  const [catalog, setCatalog] = useState<WorkspaceTableMeta[]>([]);
  const [activeId, setActiveId] = useState<string>("leads");
  const [table, setTable] = useState<WorkspaceTableResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    void listWorkspaceTables()
      .then(setCatalog)
      .catch((err) => setError(friendlyError(err)));
  }, []);

  const loadTable = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setTable(await fetchWorkspaceTable(activeId, profileId));
    } catch (err) {
      setTable(null);
      setError(friendlyError(err));
    } finally {
      setLoading(false);
    }
  }, [activeId, profileId]);

  useEffect(() => {
    void loadTable();
  }, [loadTable]);

  const cols = table?.columns ?? [];

  return (
    <div className="min-h-0 flex-1 overflow-y-auto px-6 py-4">
      <p className="mb-4 text-sm text-[var(--text-secondary)]">
        Live spreadsheet views over your pipeline, approvals, sends, and campaigns — no sample rows.
      </p>
      <div className="mb-4 flex flex-wrap gap-2">
        {(catalog.length ? catalog : [{ id: "leads", name: "Leads", description: "", columns: [] }]).map(
          (t) => (
            <button
              key={t.id}
              type="button"
              className={`rounded-lg border px-3 py-1.5 text-sm ${
                activeId === t.id
                  ? "border-[var(--gold)] text-[var(--gold)]"
                  : "border-[var(--border)] text-[var(--text-secondary)]"
              }`}
              onClick={() => setActiveId(t.id)}
            >
              {t.name}
            </button>
          )
        )}
      </div>
      {error && (
        <p className="mb-3 rounded-lg border border-[var(--danger)]/40 px-4 py-2 text-sm text-red-200">
          {error}
        </p>
      )}
      {loading && <p className="text-sm text-[var(--text-muted)]">Loading…</p>}
      {!loading && table && table.row_count === 0 && (
        <p className="rounded-xl border border-dashed border-[var(--border)] px-6 py-10 text-center text-sm text-[var(--text-muted)]">
          No rows yet. Add leads, run outreach, or connect tools — counts update from real work only.
        </p>
      )}
      {table && table.row_count > 0 && (
        <div className="overflow-x-auto rounded-xl border border-[var(--border)]">
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[var(--border)] bg-[var(--bg-secondary)] uppercase text-[var(--text-muted)]">
                {cols.map((c) => (
                  <th key={c} className="px-3 py-2">
                    {c}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {table.rows.map((row, i) => (
                <tr key={i} className="border-b border-[var(--border)]/50 hover:bg-[var(--bg-hover)]">
                  {cols.map((c) => (
                    <td key={c} className="max-w-[240px] truncate px-3 py-2 text-[var(--text-secondary)]">
                      {String(row[c] ?? "")}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
          <p className="px-3 py-2 text-xs text-[var(--text-muted)]">
            {table.row_count} row{table.row_count === 1 ? "" : "s"} · source: {table.source}
          </p>
        </div>
      )}
    </div>
  );
}
