import { apiFetch } from "./client";

export type TrainingRequirements = {
  min_vram_gb: number;
  disk_gb: number;
  estimated_hours: string;
  base_model: string;
  ci_model: string;
};

export type TrainingStatus = {
  job_id: string | null;
  phase: string;
  progress: number;
  message: string;
  metrics: { type: string; value: number; t?: string }[];
  log_tail: string[];
  error?: string | null;
};

export type EvalReport = {
  base_model: string;
  rl_model: string;
  base_metrics: Record<string, number>;
  rl_metrics: Record<string, number>;
  winner_by_metric: Record<string, string>;
};

export async function fetchTrainingRequirements(): Promise<TrainingRequirements> {
  return apiFetch("/training/requirements");
}

export async function fetchTrainingStatus(): Promise<TrainingStatus> {
  return apiFetch("/training/status");
}

export async function downloadRlModel(): Promise<{ status: string; path?: string; error?: string }> {
  return apiFetch("/training/download-rl", { method: "POST" });
}

export async function startLocalTraining(
  model = "Qwen/Qwen2.5-4B-Instruct",
  perType = 100
): Promise<{ job_id: string }> {
  return apiFetch("/training/train/local", {
    method: "POST",
    body: JSON.stringify({ model, per_type: perType }),
  });
}

export async function runBenchmarkEval(mock = true): Promise<EvalReport> {
  return apiFetch(`/training/evaluate/benchmark?mock=${mock}`, { method: "POST" });
}

export function subscribeTrainingMetrics(
  onMetric: (point: { type: string; value: number }) => void,
  onStatus: (st: Partial<TrainingStatus>) => void
): () => void {
  const base = "http://127.0.0.1:8742";
  const es = new EventSource(`${base}/training/stream`);
  es.onmessage = (ev) => {
    try {
      const data = JSON.parse(ev.data) as Record<string, unknown>;
      if (typeof data.type === "string" && typeof data.value === "number") {
        onMetric({ type: data.type, value: data.value });
      }
      if (typeof data.phase === "string") {
        onStatus({
          phase: data.phase,
          progress: data.progress as number,
          message: data.message as string,
        });
      }
    } catch {
      /* ignore parse errors */
    }
  };
  return () => es.close();
}
