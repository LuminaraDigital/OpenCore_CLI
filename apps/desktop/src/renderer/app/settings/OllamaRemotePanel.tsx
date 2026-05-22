import { useCallback, useEffect, useState } from "react";

import {
  fetchOllamaConfig,
  probeOllamaHost,
  saveOllamaHost,
  type OllamaProbe,
} from "../../lib/api/setup-api";
import { friendlyError } from "../../lib/api/client";

export function OllamaRemotePanel() {
  const [host, setHost] = useState("http://127.0.0.1:11434");
  const [probe, setProbe] = useState<OllamaProbe | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const cfg = await fetchOllamaConfig();
      setHost(cfg.ollama_host);
      setProbe(cfg.probe);
    } catch (err) {
      setMessage(friendlyError(err));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const runProbe = async () => {
    setBusy(true);
    setMessage(null);
    try {
      const p = await probeOllamaHost(host);
      setProbe(p);
      setMessage(
        p.reachable
          ? `Connected — ${p.models.length} model(s) on server`
          : p.hint || p.error || "Not reachable"
      );
    } catch (err) {
      setMessage(friendlyError(err));
    } finally {
      setBusy(false);
    }
  };

  const save = async () => {
    setBusy(true);
    setMessage(null);
    try {
      const res = await saveOllamaHost(host);
      setHost(res.ollama_host);
      setProbe(res.probe);
      setMessage(res.message);
      await window.luminara.backend.restart();
    } catch (err) {
      setMessage(friendlyError(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="luminara-card mt-8 space-y-4 p-6">
      <div>
        <h2 className="font-heading text-xl text-[var(--gold)]">Ollama (local or VPS)</h2>
        <p className="mt-1 text-sm text-[var(--text-secondary)]">
          Point Luminara at Ollama on this machine or a remote GPU VPS. Use the host root only —
          not <code className="text-xs">/v1</code> or{" "}
          <code className="text-xs">/api/chat/completions</code> (that causes HTTP 405).
        </p>
      </div>

      <label className="block text-sm text-[var(--text-secondary)]">
        OLLAMA_HOST
        <input
          type="url"
          className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg-hover)] px-3 py-2 font-mono text-sm text-[var(--text-primary)]"
          value={host}
          onChange={(e) => setHost(e.target.value)}
          placeholder="http://your-vps-ip:11434"
        />
      </label>

      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          className="btn-ghost text-sm"
          disabled={busy}
          onClick={() => void runProbe()}
        >
          Test connection
        </button>
        <button type="button" className="btn-gold text-sm" disabled={busy} onClick={() => void save()}>
          Save & restart backend
        </button>
      </div>

      {probe && (
        <div className="rounded border border-[var(--border)] bg-[var(--bg-hover)] px-3 py-2 font-mono text-xs text-[var(--text-secondary)]">
          <p>API: {probe.base_url}</p>
          <p>OpenAI-compat: {probe.openai_v1_url}</p>
          <p>
            Status: {probe.reachable ? "reachable" : "down"}
            {probe.openai_v1_ok ? " · /v1 OK" : probe.reachable ? " · /v1 check failed" : ""}
          </p>
          {probe.is_olol_proxy && (
            <p className="mt-1 text-[var(--warning)]">OLOL proxy port detected (:8000)</p>
          )}
        </div>
      )}

      {message && (
        <p
          className={`text-sm ${message.includes("Saved") || message.includes("Connected") ? "text-[var(--success)]" : "text-[var(--warning)]"}`}
        >
          {message}
        </p>
      )}

      <details className="text-xs text-[var(--text-muted)]">
        <summary className="cursor-pointer text-[var(--text-secondary)]">VPS setup (one-time)</summary>
        <pre className="mt-2 overflow-x-auto rounded bg-[var(--bg-hover)] p-3 font-mono">
{`# On Ubuntu VPS (official Ollama):
sudo bash deploy/install_ollama_vps.sh

# On your PC ~/.luminara/.env:
OLLAMA_HOST=http://76.13.184.41:11434
LUMINARA_COPILOT_PREFER_OLLAMA=1

# Optional cluster (github.com/K2/olol):
OLLAMA_HOST=http://YOUR_VPS_IP:8000`}
        </pre>
      </details>
    </section>
  );
}
