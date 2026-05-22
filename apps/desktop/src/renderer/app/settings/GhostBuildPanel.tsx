import { useCallback, useEffect, useState } from "react";

import { friendlyError } from "../../lib/api/client";
import {
  fetchGhostDatabases,
  fetchGhostStatus,
  ghostCreateMain,
  ghostDelete,
  ghostFork,
  ghostWriteSnippet,
  type GhostStatus,
} from "../../lib/api/ghost-api";

export function GhostBuildPanel() {
  const [status, setStatus] = useState<GhostStatus | null>(null);
  const [databases, setDatabases] = useState<Array<Record<string, unknown>>>([]);
  const [busy, setBusy] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [forkName, setForkName] = useState("");

  const refresh = useCallback(async () => {
    setBusy("load");
    setMessage(null);
    try {
      const s = await fetchGhostStatus();
      setStatus(s);
      if (s.authenticated) {
        const list = await fetchGhostDatabases();
        setDatabases(list.databases ?? []);
      } else {
        setDatabases([]);
      }
    } catch (err) {
      setMessage(friendlyError(err));
    } finally {
      setBusy(null);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const run = async (key: string, fn: () => Promise<void>) => {
    setBusy(key);
    setMessage(null);
    try {
      await fn();
      await refresh();
    } catch (err) {
      setMessage(friendlyError(err));
    } finally {
      setBusy(null);
    }
  };

  const backend = status?.luminara_database_backend ?? "sqlite";

  return (
    <div className="luminara-card mt-8 p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="font-heading text-xl text-[var(--gold)]">Ghost.build Postgres</h2>
          <p className="mt-1 max-w-xl text-sm text-[var(--text-secondary)]">
            Optional unlimited Postgres forks for safe experiments, PR previews, and agent scratch DBs.
            Your default SQLite database is unchanged until you add{" "}
            <code className="text-xs text-[var(--gold)]">LUMINARA_DATABASE_URL</code> to{" "}
            <code className="text-xs">~/.luminara/.env</code>.
          </p>
        </div>
        <a
          href="https://ghost.build/docs/"
          target="_blank"
          rel="noreferrer"
          className="text-xs text-[var(--gold)] underline"
        >
          Docs
        </a>
      </div>

      <div className="mt-4 grid gap-2 font-mono text-xs text-[var(--text-muted)]">
        <p>
          CLI:{" "}
          {status?.ghost_cli_installed ? (
            <span className="text-[var(--success)]">installed</span>
          ) : (
            <span className="text-[var(--warning)]">not found</span>
          )}
          {status?.ghost_cli_path ? ` · ${status.ghost_cli_path}` : ""}
        </p>
        <p>
          Auth:{" "}
          {status?.authenticated ? (
            <span className="text-[var(--success)]">logged in</span>
          ) : (
            <span className="text-[var(--warning)]">run ghost login in terminal</span>
          )}
        </p>
        <p>
          Luminara DB: <span className="text-[var(--text-primary)]">{backend}</span>
          {status?.luminara_database_url_masked
            ? ` · ${status.luminara_database_url_masked}`
            : ""}
        </p>
        {status?.registry?.main_database && (
          <p>
            Registered main:{" "}
            <span className="text-[var(--gold)]">{status.registry.main_database}</span>
            {status.registry.last_fork ? ` · last fork: ${status.registry.last_fork}` : ""}
          </p>
        )}
      </div>

      {status?.ghost_cli_kind === "ghost-cms-conflict" && (
        <div className="mt-3 rounded border border-amber-900/50 bg-amber-950/30 p-3 text-xs text-amber-100">
          <p className="font-medium text-amber-200">Wrong `ghost` on PATH (Ghost CMS ghost-cli)</p>
          <p className="mt-1 text-[var(--text-secondary)]">
            npm&apos;s <code className="text-[10px]">ghost</code> is the blog CMS CLI, not{" "}
            <a
              href="https://github.com/timescale/ghost"
              target="_blank"
              rel="noreferrer"
              className="text-[var(--gold)] underline"
            >
              ghost.build
            </a>
            . Install Timescale Ghost separately, then set{" "}
            <code className="text-[10px]">GHOST_CLI</code> if needed.
          </p>
          {status.ghost_cms_conflict_path && (
            <p className="mt-1 font-mono text-[10px] opacity-80">{status.ghost_cms_conflict_path}</p>
          )}
        </div>
      )}

      {!status?.ghost_cli_installed && (
        <pre className="mt-3 overflow-x-auto rounded border border-[var(--border)] bg-[var(--bg)] p-3 text-[11px] text-[var(--text-secondary)]">
          {status?.error ? `${status.error}\n\n` : ""}
          {status?.install_hint ?? "curl -fsSL https://install.ghost.build | sh"}
          {status?.install_hint_env ? `\n${status.install_hint_env}` : ""}
        </pre>
      )}

      {message && <p className="mt-3 text-sm text-red-300">{message}</p>}

      <div className="mt-4 flex flex-wrap gap-2">
        <button type="button" className="btn-ghost text-sm" disabled={!!busy} onClick={() => void refresh()}>
          Refresh
        </button>
        <button
          type="button"
          className="btn-gold text-sm"
          disabled={!!busy || !status?.authenticated}
          onClick={() =>
            void run("main", async () => {
              const res = await ghostCreateMain();
              setMessage(`Main DB: ${res.main_database}. ${res.env_line}`);
            })
          }
        >
          {busy === "main" ? "Creating…" : "Create luminara-main"}
        </button>
        <button
          type="button"
          className="btn-ghost text-sm"
          disabled={!!busy || !status?.authenticated}
          onClick={() =>
            void run("fork", async () => {
              const res = await ghostFork(
                forkName.trim() ? { name: forkName.trim() } : undefined
              );
              setMessage(`Fork ${res.fork_name} ready. Snippet: ${res.env_line}`);
            })
          }
        >
          {busy === "fork" ? "Forking…" : "Fork snapshot"}
        </button>
      </div>

      <label className="mt-3 block text-xs text-[var(--text-muted)]">Custom fork name (optional)</label>
      <input
        className="input mt-1 max-w-sm"
        value={forkName}
        onChange={(e) => setForkName(e.target.value)}
        placeholder="luminara-preview-pr-42"
      />

      {databases.length > 0 && (
        <div className="mt-4 overflow-x-auto rounded border border-[var(--border)]">
          <table className="w-full text-left text-xs">
            <thead className="bg-[var(--bg)] text-[var(--text-muted)]">
              <tr>
                <th className="px-3 py-2">Name</th>
                <th className="px-3 py-2">Actions</th>
              </tr>
            </thead>
            <tbody>
              {databases.map((db, i) => {
                const name = String(db.name ?? db.id ?? `db-${i}`);
                const isMain = name === status?.registry?.main_database;
                return (
                  <tr key={name} className="border-t border-[var(--border)]">
                    <td className="px-3 py-2 font-mono text-[var(--text-primary)]">
                      {name}
                      {isMain ? (
                        <span className="ml-2 text-[var(--gold)]">main</span>
                      ) : null}
                    </td>
                    <td className="px-3 py-2">
                      <button
                        type="button"
                        className="btn-ghost mr-2 py-1 text-[10px]"
                        disabled={!!busy}
                        onClick={() =>
                          void run(`snip-${name}`, async () => {
                            const res = await ghostWriteSnippet(name);
                            setMessage(`Wrote ${res.snippet_path}`);
                          })
                        }
                      >
                        Env snippet
                      </button>
                      {!isMain && (
                        <button
                          type="button"
                          className="btn-ghost py-1 text-[10px] text-[var(--danger)]"
                          disabled={!!busy}
                          onClick={() => {
                            if (!confirm(`Delete Ghost database ${name}?`)) return;
                            void run(`del-${name}`, async () => {
                              await ghostDelete(name);
                              setMessage(`Deleted ${name}`);
                            });
                          }}
                        >
                          Delete
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      <p className="mt-4 text-[10px] text-[var(--text-muted)]">
        Workflows: fork before risky migrations · per-PR preview DB · agent scratch databases ·
        compare schemas in parallel. Install MCP with <code>ghost init</code> for Cursor agents.
      </p>
    </div>
  );
}
