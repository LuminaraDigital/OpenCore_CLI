import { useCallback, useEffect, useState } from "react";

import {
  clearClawSessions,
  fetchClawStatus,
  portClawSkills,
  runClawHealthCheck,
  type ClawStatus,
} from "../../lib/api/execution-api";
import { fetchWithFallback } from "../../lib/api/fetch-with-fallback";
import { isDemoEnabled } from "../../lib/api/honest-mode";

const EMPTY_CLAW_STATUS: ClawStatus = {
  present: false,
  doctor_ok: false,
  message: "Claw not configured — run health check after backend is up.",
  active_sessions: 0,
  ollama_configured: false,
  sessions: [],
};

const DEMO_CLAW_STATUS: ClawStatus = {
  ...EMPTY_CLAW_STATUS,
  message: "Demo mode",
  last_batch: {
    timestamp: new Date().toISOString(),
    business_count: 0,
    elapsed_seconds: 0,
    seconds_per_business: 0,
  },
};

export function ClawMonitor() {
  const [status, setStatus] = useState<ClawStatus | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    const data = await fetchWithFallback(
      () => fetchClawStatus(),
      isDemoEnabled() ? DEMO_CLAW_STATUS : EMPTY_CLAW_STATUS
    );
    setStatus(data);
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const onHealthCheck = async () => {
    setBusy(true);
    setMessage(null);
    try {
      const data = await fetchWithFallback(
        () => runClawHealthCheck(),
        isDemoEnabled() ? DEMO_CLAW_STATUS : EMPTY_CLAW_STATUS
      );
      setStatus(data);
      setMessage(data.doctor_ok ? "Health check passed" : data.message);
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Health check failed");
    } finally {
      setBusy(false);
    }
  };

  const onClearSessions = async () => {
    setBusy(true);
    try {
      const res = await clearClawSessions();
      setMessage(`Cleared ${res.cleared} session(s)`);
      await refresh();
    } catch {
      setMessage("Could not clear sessions");
    } finally {
      setBusy(false);
    }
  };

  const onPortSkills = async () => {
    setBusy(true);
    try {
      const res = await portClawSkills();
      setMessage(`Ported ${Object.keys(res.ported).length} skills to .claw/skills/`);
    } catch {
      setMessage("Skill port failed");
    } finally {
      setBusy(false);
    }
  };

  const s = status ?? EMPTY_CLAW_STATUS;
  const perBiz = s.last_batch?.seconds_per_business;
  const targetMet = perBiz !== undefined && perBiz < 5;

  return (
    <section className="luminara-card mt-6 p-6">
      <h2 className="font-heading text-xl text-[var(--gold)]">Claw Code execution</h2>
      <p className="mt-1 font-body text-sm text-[var(--text-secondary)]">
        Rust harness for parallel ICP research, email variants, and sandboxed tool runs.
      </p>

      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        <Metric
          label="Binary"
          value={s.present ? "Installed" : "Not found"}
          accent={s.present ? "var(--success)" : "var(--danger)"}
        />
        <Metric
          label="Doctor"
          value={s.doctor_ok ? "Healthy" : "Check required"}
          accent={s.doctor_ok ? "var(--success)" : "var(--warning)"}
        />
        <Metric label="Active sessions" value={String(s.active_sessions)} />
        <Metric
          label="Avg / business"
          value={
            perBiz !== undefined ? `${perBiz}s` : "—"
          }
          accent={targetMet ? "var(--gold)" : undefined}
          hint="Target under 5s with claw"
        />
      </div>

      {s.last_batch?.timestamp && (
        <p className="mt-3 font-body text-xs text-[var(--text-muted)]">
          Last batch: {s.last_batch.business_count ?? 0} businesses in{" "}
          {s.last_batch.elapsed_seconds ?? "—"}s (
          {new Date(s.last_batch.timestamp).toLocaleString()})
        </p>
      )}

      {message && (
        <p className="mt-2 font-body text-sm text-[var(--gold-light)]">{message}</p>
      )}

      <div className="mt-4 flex flex-wrap gap-2">
        <button type="button" className="btn-gold text-sm" disabled={busy} onClick={() => void onHealthCheck()}>
          Run health check
        </button>
        <button type="button" className="btn-ghost text-sm" disabled={busy} onClick={() => void onPortSkills()}>
          Port skills
        </button>
        <button type="button" className="btn-ghost text-sm" disabled={busy} onClick={() => void onClearSessions()}>
          Clear sessions
        </button>
        <button type="button" className="btn-ghost text-sm" disabled={busy} onClick={() => void refresh()}>
          Refresh
        </button>
      </div>

      {s.binary_path && (
        <p className="mt-3 truncate font-body text-xs text-[var(--text-muted)]">
          {s.binary_path}
        </p>
      )}
    </section>
  );
}

function Metric({
  label,
  value,
  accent,
  hint,
}: {
  label: string;
  value: string;
  accent?: string;
  hint?: string;
}) {
  return (
    <div className="rounded-lg border border-[var(--border)] bg-[#161616] p-3">
      <p className="font-body text-xs uppercase tracking-wide text-[var(--text-muted)]">
        {label}
      </p>
      <p
        className="mt-1 font-heading text-2xl"
        style={{ color: accent ?? "var(--gold)" }}
      >
        {value}
      </p>
      {hint && (
        <p className="font-body text-[10px] text-[var(--text-muted)]">{hint}</p>
      )}
    </div>
  );
}
