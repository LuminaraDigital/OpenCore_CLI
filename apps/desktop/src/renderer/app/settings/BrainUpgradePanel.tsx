import { useCallback, useEffect, useMemo, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { friendlyError } from "../../lib/api/client";
import { fetchWithFallback } from "../../lib/api/fetch-with-fallback";
import {
  downloadRlModel,
  fetchTrainingRequirements,
  fetchTrainingStatus,
  runBenchmarkEval,
  startLocalTraining,
  subscribeTrainingMetrics,
  type TrainingRequirements,
  type TrainingStatus,
} from "../../lib/api/training-api";

const PHASE_LABELS: Record<string, string> = {
  idle: "Ready",
  download_base: "Phase 1 — Downloading base model",
  download_datasets: "Phase 2 — Downloading training datasets",
  sft: "Phase 3 — SFT training",
  grpo: "Phase 4 — GRPO RL tuning",
  obliteratus: "Phase 5 — OBLITERATUS abliteration",
  gguf_ollama: "Phase 6 — GGUF + Ollama registration",
  done: "Done — Your Luminara Brain has levelled up.",
  failed: "Training failed",
};

const MOCK_REQ: TrainingRequirements = {
  min_vram_gb: 8,
  disk_gb: 20,
  estimated_hours: "2-4",
  base_model: "Qwen/Qwen2.5-4B-Instruct",
  ci_model: "Qwen/Qwen2.5-1.5B-Instruct",
};

export function BrainUpgradePanel() {
  const [req, setReq] = useState<TrainingRequirements | null>(null);
  const [status, setStatus] = useState<TrainingStatus | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [chartPoints, setChartPoints] = useState<
    { idx: number; loss?: number; reward?: number }[]
  >([]);
  const [benchmark, setBenchmark] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    const [r, s] = await Promise.all([
      fetchWithFallback(() => fetchTrainingRequirements(), MOCK_REQ),
      fetchWithFallback(() => fetchTrainingStatus(), {
        job_id: null,
        phase: "idle",
        progress: 0,
        message: "",
        metrics: [],
        log_tail: [],
      }),
    ]);
    setReq(r);
    setStatus(s);
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    const unsub = subscribeTrainingMetrics(
      (pt) => {
        setChartPoints((prev) => {
          const next = [...prev, { idx: prev.length, [pt.type]: pt.value }];
          return next.slice(-120);
        });
      },
      (partial) => {
        setStatus((s) => (s ? { ...s, ...partial } : (partial as TrainingStatus)));
      }
    );
    return unsub;
  }, []);

  useEffect(() => {
    if (!status?.job_id || status.phase === "done" || status.phase === "failed") return;
    const id = setInterval(() => void refresh(), 3000);
    return () => clearInterval(id);
  }, [status?.job_id, status?.phase, refresh]);

  const phaseLabel = useMemo(() => {
    const p = status?.phase ?? "idle";
    return PHASE_LABELS[p] ?? p;
  }, [status?.phase]);

  const onDownload = async () => {
    setBusy(true);
    setMessage(null);
    try {
      const res = await fetchWithFallback(() => downloadRlModel(), {
        status: "partial",
        path: "offline",
      });
      setMessage(
        res.status === "ok"
          ? "Downloaded and registered luminara-brain-rl in Ollama."
          : `Download: ${res.status}${res.error ? ` — ${res.error}` : ""}`
      );
    } catch (err) {
      setMessage(friendlyError(err));
    } finally {
      setBusy(false);
    }
  };

  const onTrain = async () => {
    setBusy(true);
    setChartPoints([]);
    setMessage(null);
    try {
      const { job_id } = await startLocalTraining();
      setMessage(`Training started (${job_id.slice(0, 8)}…)`);
      await refresh();
    } catch (err) {
      setMessage(friendlyError(err));
    } finally {
      setBusy(false);
    }
  };

  const onBenchmark = async () => {
    setBusy(true);
    try {
      const report = await fetchWithFallback(
        () => runBenchmarkEval(true),
        {
          base_model: "luminara-brain-balanced",
          rl_model: "luminara-brain-rl",
          winner_by_metric: { react_format_rate: "luminara-brain-rl" },
        } as never
      );
      const wins = Object.values(report.winner_by_metric || {}).filter((v) =>
        String(v).includes("rl")
      ).length;
      setBenchmark(`Benchmark (mock): RL wins ${wins} metrics`);
    } catch (err) {
      setBenchmark(friendlyError(err));
    } finally {
      setBusy(false);
    }
  };

  const r = req ?? MOCK_REQ;
  const progress = status?.progress ?? 0;

  return (
    <section className="luminara-card mt-6 p-6">
      <h2 className="font-heading text-xl text-[var(--gold)]">Upgrade Your Luminara Brain</h2>
      <p className="mt-1 font-body text-sm text-[var(--text-secondary)]">
        OpenManus-RL fine-tuning + OBLITERATUS — ReAct reasoning specialised for marketing.
      </p>

      <div className="mt-5 flex flex-col gap-3 sm:flex-row">
        <button type="button" className="btn-gold flex-1" disabled={busy} onClick={() => void onDownload()}>
          Download Latest RL Model
        </button>
        <button
          type="button"
          className="btn-ghost flex-1"
          disabled={busy}
          onClick={() => setShowAdvanced((v) => !v)}
        >
          {showAdvanced ? "Hide" : "Train Locally"} (advanced)
        </button>
      </div>

      {showAdvanced && (
        <div className="mt-4 rounded-lg border border-[var(--border)] bg-[#141414] p-4 text-sm">
          <ul className="space-y-1 text-[var(--text-secondary)]">
            <li>GPU: {r.min_vram_gb}GB VRAM minimum (4B model)</li>
            <li>Disk: ~{r.disk_gb}GB free</li>
            <li>Time: {r.estimated_hours} hours typical</li>
            <li>Base weights: {r.base_model}</li>
          </ul>
          <button
            type="button"
            className="btn-gold mt-4"
            disabled={busy || (status?.phase !== "idle" && status?.phase !== "done" && status?.phase !== "failed")}
            onClick={() => void onTrain()}
          >
            Start local training pipeline
          </button>
        </div>
      )}

      {(status?.job_id || progress > 0) && (
        <div className="mt-5">
          <p className="text-xs uppercase text-[var(--text-muted)]">{phaseLabel}</p>
          <div className="mt-2 h-2 overflow-hidden rounded-full bg-[#2a2a2a]">
            <div
              className="h-full bg-[var(--gold)] transition-all duration-500"
              style={{ width: `${progress}%` }}
            />
          </div>
          {status?.message && (
            <p className="mt-2 font-body text-xs text-[var(--text-secondary)]">{status.message}</p>
          )}
        </div>
      )}

      {chartPoints.length > 0 && (
        <div className="mt-6 h-48">
          <p className="mb-2 text-xs uppercase text-[var(--text-muted)]">Training metrics (live)</p>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartPoints}>
              <CartesianGrid stroke="#333" strokeDasharray="3 3" />
              <XAxis dataKey="idx" tick={{ fill: "#888", fontSize: 10 }} />
              <YAxis tick={{ fill: "#888", fontSize: 10 }} />
              <Tooltip contentStyle={{ background: "#1a1a1a", border: "1px solid #333" }} />
              <Legend />
              <Line type="monotone" dataKey="loss" stroke="#c9a84c" dot={false} strokeWidth={2} />
              <Line type="monotone" dataKey="reward" stroke="#6bcf7f" dot={false} strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      <div className="mt-4 flex flex-wrap gap-2">
        <button type="button" className="btn-ghost text-xs" disabled={busy} onClick={() => void onBenchmark()}>
          Run benchmark comparison
        </button>
        <button type="button" className="btn-ghost text-xs" disabled={busy} onClick={() => void refresh()}>
          Refresh status
        </button>
      </div>

      {message && <p className="mt-3 text-sm text-[var(--text-primary)]">{message}</p>}
      {benchmark && <p className="mt-2 text-xs text-[var(--text-muted)]">{benchmark}</p>}
      {status?.error && <p className="mt-2 text-sm text-[var(--danger)]">{status.error}</p>}

      <p className="mt-4 font-body text-[10px] text-[var(--text-muted)]">
        After training:{" "}
        <code className="text-[var(--gold)]">ollama create luminara-brain-rl -f ./models/Modelfile.rl</code>
      </p>
    </section>
  );
}
