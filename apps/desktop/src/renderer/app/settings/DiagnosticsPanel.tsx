import { useCallback, useEffect, useState } from "react";

import {
  fetchOllamaConfig,
  probeOllamaHost,
  type OllamaProbe,
} from "../../lib/api/setup-api";

type HealthIndicator = "ok" | "warn" | "error";

type DiagnosticsReport = {
  collected_at: string;
  app_version: string;
  health: Record<string, HealthIndicator>;
  ollama_running: boolean;
  fastapi_running: boolean;
  qdrant_running: boolean;
  sqlite_path: string | null;
  ollama_models_installed: string[];
  connectors_connected: number;
  recent_errors: string[];
  [key: string]: unknown;
};

type Props = {
  profileId: string;
};

function dotClass(state: HealthIndicator): string {
  if (state === "ok") return "bg-[var(--success)]";
  if (state === "warn") return "bg-[var(--warning)]";
  return "bg-[var(--danger)]";
}

const HEALTH_LABELS: Record<string, string> = {
  ollama: "Ollama",
  fastapi: "FastAPI",
  qdrant: "Qdrant",
  sqlite: "SQLite",
  model: "Brain model",
  connectors: "Connectors",
};

export function DiagnosticsPanel({ profileId }: Props) {
  const [report, setReport] = useState<DiagnosticsReport | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [updateInfo, setUpdateInfo] = useState<string | null>(null);
  const [resetPhrase, setResetPhrase] = useState("");
  const [showResetAll, setShowResetAll] = useState(false);
  const [ollamaHost, setOllamaHost] = useState("");
  const [ollamaProbe, setOllamaProbe] = useState<OllamaProbe | null>(null);

  const runDiagnostic = useCallback(async () => {
    setBusy("diag");
    setMessage(null);
    try {
      const r = await window.luminara.diagnostics.collect();
      setReport(r as DiagnosticsReport);
    } catch (err) {
      setMessage(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(null);
    }
  }, []);

  useEffect(() => {
    void runDiagnostic();
  }, [runDiagnostic]);

  useEffect(() => {
    void fetchOllamaConfig()
      .then((cfg) => {
        setOllamaHost(cfg.ollama_host);
        setOllamaProbe(cfg.probe);
      })
      .catch(() => {});
  }, []);

  const exportReport = async () => {
    if (!report) return;
    setBusy("export");
    const res = await window.luminara.diagnostics.exportReport(report);
    setMessage(res.savedTo ? `Saved to ${res.savedTo}` : res.error ?? "Export failed");
    setBusy(null);
  };

  return (
    <div className="space-y-8">
      <section>
        <h2 className="font-heading text-xl text-[var(--gold)]">System Health</h2>
        <p className="mt-1 text-sm text-[var(--text-secondary)]">
          Local services used by Luminara — no data leaves your machine unless you export a report.
        </p>

        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {Object.entries(HEALTH_LABELS).map(([key, label]) => {
            const state = (report?.health?.[key] as HealthIndicator) ?? "warn";
            return (
              <div
                key={key}
                className="flex items-center gap-3 rounded-lg border border-[var(--border)] bg-[var(--bg-card)] px-4 py-3"
              >
                <span className={`h-2.5 w-2.5 rounded-full ${dotClass(state)}`} />
                <span className="font-body text-sm text-[var(--text-primary)]">{label}</span>
              </div>
            );
          })}
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          <button
            type="button"
            className="btn-gold text-sm"
            disabled={busy === "diag"}
            onClick={() => void runDiagnostic()}
          >
            Run full diagnostic
          </button>
          <button
            type="button"
            className="btn-ghost text-sm"
            disabled={!report || busy === "export"}
            onClick={() => void exportReport()}
          >
            Export report
          </button>
        </div>

        {report && (
          <pre className="mt-4 max-h-64 overflow-auto rounded-lg border border-[var(--border)] bg-[var(--bg-hover)] p-3 font-mono text-xs text-[var(--text-secondary)]">
            {JSON.stringify(
              {
                app_version: report.app_version,
                ollama_running: report.ollama_running,
                fastapi_running: report.fastapi_running,
                qdrant_running: report.qdrant_running,
                models: report.ollama_models_installed,
                connectors: report.connectors_connected,
              },
              null,
              2
            )}
          </pre>
        )}
      </section>

      <section>
        <h2 className="font-heading text-xl text-[var(--gold)]">Remote Ollama / browser-use</h2>
        <p className="mt-1 text-sm text-[var(--text-secondary)]">
          Luminara uses the host root only (e.g. <code className="text-[var(--gold)]">http://vps:11434</code>
          ) — not <code className="text-[var(--gold)]">/api/chat/completions</code> (HTTP 405 per{" "}
          <a
            className="text-[var(--gold)] underline"
            href="https://github.com/browser-use/browser-use/discussions/1500"
            target="_blank"
            rel="noreferrer"
          >
            browser-use #1500
          </a>
          ). OLOL proxies use the same shape on port 8000.
        </p>
        <p className="mt-2 font-mono text-xs text-[var(--text-muted)]">
          Configured: {ollamaHost || "—"}
        </p>
        {ollamaProbe && (
          <pre className="mt-2 max-h-40 overflow-auto rounded-lg border border-[var(--border)] bg-[var(--bg-hover)] p-3 font-mono text-xs text-[var(--text-secondary)]">
            {JSON.stringify(
              {
                reachable: ollamaProbe.reachable,
                openai_v1_ok: ollamaProbe.openai_v1_ok,
                base_url: ollamaProbe.base_url,
                models: ollamaProbe.models?.slice(0, 8),
                error: ollamaProbe.error,
                hint: ollamaProbe.hint,
              },
              null,
              2
            )}
          </pre>
        )}
        <button
          type="button"
          className="btn-ghost mt-3 text-sm"
          disabled={busy === "ollama-probe"}
          onClick={() => {
            setBusy("ollama-probe");
            void probeOllamaHost()
              .then((p) => {
                setOllamaProbe(p);
                setMessage(
                  p.reachable
                    ? `Ollama OK — ${p.models?.length ?? 0} model(s)`
                    : p.hint || p.error || "Probe failed"
                );
              })
              .catch((err) =>
                setMessage(err instanceof Error ? err.message : String(err))
              )
              .finally(() => setBusy(null));
          }}
        >
          Probe configured Ollama
        </button>
      </section>

      <section>
        <h2 className="font-heading text-xl text-[var(--gold)]">Repair tools</h2>
        <div className="mt-3 grid gap-2 sm:grid-cols-2">
          <RepairButton
            label="Restart AI runtime"
            description="Restart Ollama and the local FastAPI backend"
            busy={busy === "runtime"}
            onClick={async () => {
              setBusy("runtime");
              const r = await window.luminara.diagnostics.repairRuntime();
              setReport(r as DiagnosticsReport);
              setMessage("Runtime restart completed");
              setBusy(null);
            }}
          />
          <RepairButton
            label="Re-download brain model"
            description="Pull the Luminara brain model via Ollama again"
            busy={busy === "model"}
            onClick={async () => {
              setBusy("model");
              const r = await window.luminara.diagnostics.pullModel("balanced");
              setMessage(r.success ? `Pulled ${r.model}` : r.error ?? "Pull failed");
              setBusy(null);
            }}
          />
          <RepairButton
            label="Rebuild memory index"
            description="Re-embed Business DNA into Qdrant"
            busy={busy === "memory"}
            onClick={async () => {
              setBusy("memory");
              const r = await window.luminara.diagnostics.rebuildMemory(profileId);
              setMessage(r.success ? "Memory index rebuilt" : r.error ?? "Rebuild failed");
              setBusy(null);
            }}
          />
          <RepairButton
            label="Reset this profile"
            description="Clear leads, reports, and DNA for this profile only"
            busy={busy === "profile"}
            onClick={async () => {
              if (!confirm(`Delete all data for profile "${profileId}"? This cannot be undone.`)) {
                return;
              }
              setBusy("profile");
              const r = await window.luminara.diagnostics.resetProfile(profileId);
              setMessage(r.success ? "Profile reset" : r.error ?? "Reset failed");
              setBusy(null);
            }}
          />
        </div>

        <div className="mt-4 rounded-lg border border-[var(--danger)]/40 bg-[var(--danger)]/5 p-4">
          <p className="font-heading text-sm text-[var(--danger)]">Reset all (nuclear)</p>
          <p className="mt-1 text-xs text-[var(--text-muted)]">
            Deletes the entire Luminara home directory. Type RESET LUMINARA to confirm.
          </p>
          {showResetAll ? (
            <div className="mt-3 flex flex-wrap gap-2">
              <input
                className="input max-w-xs"
                value={resetPhrase}
                onChange={(e) => setResetPhrase(e.target.value)}
                placeholder="RESET LUMINARA"
              />
              <button
                type="button"
                className="btn-ghost border-[var(--danger)] text-[var(--danger)]"
                disabled={busy === "reset-all"}
                onClick={async () => {
                  setBusy("reset-all");
                  const r = await window.luminara.diagnostics.resetAll(resetPhrase);
                  setMessage(r.success ? r.message ?? "Reset complete" : r.error ?? "Failed");
                  setBusy(null);
                }}
              >
                Confirm reset all
              </button>
              <button type="button" className="btn-ghost text-xs" onClick={() => setShowResetAll(false)}>
                Cancel
              </button>
            </div>
          ) : (
            <button
              type="button"
              className="btn-ghost mt-3 text-xs text-[var(--danger)]"
              onClick={() => setShowResetAll(true)}
            >
              Show reset all…
            </button>
          )}
        </div>
      </section>

      <section>
        <h2 className="font-heading text-xl text-[var(--gold)]">Updates</h2>
        <p className="mt-1 text-sm text-[var(--text-secondary)]">
          Current version: {report?.app_version ?? "—"}
          {updateInfo ? ` · Latest: ${updateInfo}` : ""}
        </p>
        <div className="mt-3 flex gap-2">
          <button
            type="button"
            className="btn-ghost text-sm"
            onClick={() => void window.luminara.updates.checkForUpdates()}
          >
            Check for updates
          </button>
          <button
            type="button"
            className="btn-gold text-sm"
            onClick={() => void window.luminara.updates.installUpdate()}
          >
            Install update
          </button>
        </div>
      </section>

      {message && (
        <p className="rounded-lg border border-[var(--border)] bg-[var(--bg-card)] px-4 py-2 text-sm text-[var(--text-secondary)]">
          {message}
        </p>
      )}
    </div>
  );
}

function RepairButton({
  label,
  description,
  busy,
  onClick,
}: {
  label: string;
  description: string;
  busy: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      disabled={busy}
      onClick={() => void onClick()}
      className="rounded-lg border border-[var(--border)] bg-[var(--bg-card)] p-4 text-left hover:border-[var(--gold-dim)] disabled:opacity-50"
    >
      <p className="font-heading text-sm text-[var(--text-primary)]">{label}</p>
      <p className="mt-1 font-body text-xs text-[var(--text-muted)]">{description}</p>
    </button>
  );
}
