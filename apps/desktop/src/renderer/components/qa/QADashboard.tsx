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
import {
  applySoulUpdate,
  EMPLOYEES,
  fetchDriftDetail,
  fetchDriftGrid,
  fetchQualityTrend,
  fetchRecentFindings,
  qaExportUrl,
  type DriftStatus,
  type QAFinding,
} from "../../lib/api/qa-api";
import "./qa-dashboard.css";

const CHART_COLORS = [
  "#c9a84c",
  "#6fcf97",
  "#5b9bd5",
  "#e8a030",
  "#e85454",
  "#b388ff",
  "#80cbc4",
];

type Props = {
  onViewKanban?: (taskId?: string) => void;
};

function driftIcon(type: DriftStatus["drift_type"]) {
  if (type === "improving") return <span className="qa-drift qa-drift--improving">▲</span>;
  if (type === "declining") return <span className="qa-drift qa-drift--declining">▼</span>;
  if (type === "inconsistent") return <span className="qa-drift qa-drift--inconsistent">≈</span>;
  return <span className="qa-drift qa-drift--stable">→</span>;
}

function initials(name: string) {
  return name
    .split("-")
    .map((p) => p[0])
    .join("")
    .toUpperCase()
    .slice(0, 2);
}

export function QADashboard({ onViewKanban }: Props) {
  const [grid, setGrid] = useState<DriftStatus[]>([]);
  const [findings, setFindings] = useState<QAFinding[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [drilldown, setDrilldown] = useState<Record<string, unknown> | null>(null);
  const [trendDays, setTrendDays] = useState(30);
  const [trend, setTrend] = useState<Record<string, string | number>[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [d, f, t] = await Promise.all([
        fetchDriftGrid(),
        fetchRecentFindings(),
        fetchQualityTrend(trendDays),
      ]);
      setGrid(d.employees);
      setFindings(f.findings);
      setTrend(t.series);
    } catch (err) {
      setError(friendlyError(err));
    }
  }, [trendDays]);

  useEffect(() => {
    void load();
  }, [load]);

  const openDrilldown = useCallback(async (name: string) => {
    setSelected(name);
    try {
      const detail = await fetchDriftDetail(name);
      setDrilldown(detail as unknown as Record<string, unknown>);
    } catch {
      setDrilldown(null);
    }
  }, []);

  const onUpdateSoul = useCallback(
    async (f: QAFinding) => {
      setBusy(f.task_id);
      try {
        await applySoulUpdate(
          f.employee_name,
          f.task_id,
          f.finding || "QA finding — adjust approach per audit.",
          f.recommended_action === "update_prompt",
        );
        await load();
      } catch (err) {
        setError(friendlyError(err));
      } finally {
        setBusy(null);
      }
    },
    [load],
  );

  const chartEmployees = useMemo(() => {
    const keys = new Set<string>();
    trend.forEach((row) => {
      Object.keys(row).forEach((k) => {
        if (k !== "date") keys.add(k);
      });
    });
    return Array.from(keys);
  }, [trend]);

  const gridByName = useMemo(() => {
    const m = new Map<string, DriftStatus>();
    grid.forEach((g) => m.set(g.employee_name, g));
    return EMPLOYEES.map(
      (name) =>
        m.get(name) ?? {
          employee_name: name,
          drift_type: "stable" as const,
          magnitude: 0,
          avg_qa_score: 0.75,
          quality_score: 0.75,
          trigger_actions: [],
        },
    );
  }, [grid]);

  return (
    <div className="qa-dashboard">
      <header className="flex items-center justify-between">
        <h1>QA Audit</h1>
        <button
          type="button"
          className="qa-btn qa-btn--ghost"
          onClick={() => window.open(qaExportUrl(trendDays), "_blank")}
        >
          Export CSV
        </button>
      </header>

      {error && <p className="text-sm text-[#e85454]">{error}</p>}

      <div className="qa-columns">
        <section>
          <h2 className="mb-3 font-heading text-sm text-[#c9a84c]">Employee Health</h2>
          <div className="qa-employee-grid">
            {gridByName.map((emp) => (
              <button
                key={emp.employee_name}
                type="button"
                className={`qa-employee-card text-left ${
                  selected === emp.employee_name ? "qa-employee-card--selected" : ""
                }`}
                onClick={() => void openDrilldown(emp.employee_name)}
              >
                <div className="qa-avatar">{initials(emp.employee_name)}</div>
                <h3>{emp.employee_name.replace(/-/g, " ")}</h3>
                <div className="flex items-center justify-between">
                  <div className="qa-score-bar flex-1 mr-2">
                    <div
                      className="qa-score-fill"
                      style={{ width: `${Math.round(emp.quality_score * 100)}%` }}
                    />
                  </div>
                  {driftIcon(emp.drift_type)}
                </div>
                <p className="text-[10px] text-[#888]">
                  Quality {Math.round(emp.quality_score * 100)}%
                </p>
              </button>
            ))}
          </div>
          {selected && drilldown && (
            <div className="qa-drilldown">
              <strong>{selected}</strong>
              <pre className="mt-2 whitespace-pre-wrap text-[#aaa]">
                {JSON.stringify(drilldown, null, 2)}
              </pre>
            </div>
          )}
        </section>

        <section className="qa-findings-panel">
          <h2 className="mb-3 font-heading text-sm text-[#c9a84c]">Recent QA Findings</h2>
          {findings.length === 0 && (
            <p className="text-sm text-[#666]">No audit findings yet. Run a weekly QA cycle.</p>
          )}
          {findings.map((f) => (
            <div key={`${f.task_id}-${f.created_at}`} className="qa-finding-row">
              <p className="qa-finding-meta">
                {f.task_type} · {f.employee_name} · QA {Math.round(f.qa_score * 100)}%
              </p>
              <p className="text-sm">{f.finding || "No detail recorded."}</p>
              <div className="qa-finding-actions">
                <button
                  type="button"
                  className="qa-btn qa-btn--gold"
                  disabled={busy === f.task_id}
                  onClick={() => void onUpdateSoul(f)}
                >
                  Update SOUL
                </button>
                <button
                  type="button"
                  className="qa-btn qa-btn--ghost"
                  onClick={() => {
                    sessionStorage.setItem("luminara_kanban_focus_task", f.task_id);
                    onViewKanban?.(f.task_id);
                  }}
                >
                  View Original Output
                </button>
              </div>
            </div>
          ))}
        </section>
      </div>

      <section className="qa-chart-section">
        <div className="qa-chart-toolbar">
          <h2 className="font-heading text-sm text-[#c9a84c]">Quality trend</h2>
          <div className="qa-range-btns">
            {[7, 30, 90].map((d) => (
              <button
                key={d}
                type="button"
                className={trendDays === d ? "active" : ""}
                onClick={() => setTrendDays(d)}
              >
                {d}d
              </button>
            ))}
          </div>
        </div>
        <ResponsiveContainer width="100%" height={260}>
          <LineChart data={trend}>
            <CartesianGrid stroke="#2a2a2a" />
            <XAxis dataKey="date" stroke="#666" tick={{ fontSize: 10 }} />
            <YAxis domain={[0, 1]} stroke="#666" tick={{ fontSize: 10 }} />
            <Tooltip contentStyle={{ background: "#1a1a1a", border: "1px solid #333" }} />
            <Legend />
            {chartEmployees.map((emp, i) => (
              <Line
                key={emp}
                type="monotone"
                dataKey={emp}
                stroke={CHART_COLORS[i % CHART_COLORS.length]}
                dot={false}
                strokeWidth={2}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </section>
    </div>
  );
}
