export type MetricBlock = {
  value: number | string;
  delta: number;
  trend: "up" | "down" | "flat";
};

export type WeeklyReportArgs = {
  sessions: MetricBlock;
  conversions: MetricBlock;
  adSpend: MetricBlock;
  topQuery: MetricBlock;
  onViewFullReport?: () => void;
};

function MetricCard({
  label,
  metric,
  delayMs,
}: {
  label: string;
  metric: MetricBlock;
  delayMs: number;
}) {
  const arrow =
    metric.trend === "up" ? "▲" : metric.trend === "down" ? "▼" : "—";
  const deltaColor =
    metric.trend === "up"
      ? "text-[var(--success)]"
      : metric.trend === "down"
        ? "text-[var(--danger)]"
        : "text-[var(--text-muted)]";

  return (
    <div
      className="flex-1 min-w-[120px] border-r border-[var(--gold)]/20 px-3 last:border-r-0 animate-[fadeIn_400ms_ease_both]"
      style={{ animationDelay: `${delayMs}ms` }}
    >
      <p className="font-body text-xs uppercase tracking-wide text-[var(--text-muted)]">
        {label}
      </p>
      <p className="mt-1 font-heading text-2xl text-[var(--gold)]">
        {typeof metric.value === "number"
          ? metric.value.toLocaleString()
          : metric.value}
      </p>
      <p className={`font-body text-xs ${deltaColor}`}>
        {arrow} {Math.abs(metric.delta)}%
      </p>
    </div>
  );
}

export function WeeklyReportAction({
  sessions,
  conversions,
  adSpend,
  topQuery,
  onViewFullReport,
}: WeeklyReportArgs) {
  return (
    <article className="luminara-action-card">
      <p className="luminara-action-label">Weekly intelligence</p>
      <div className="mt-3 flex flex-wrap gap-0 rounded-xl border border-[var(--border)] bg-[#161616]/80 p-3">
        <MetricCard label="Sessions" metric={sessions} delayMs={0} />
        <MetricCard label="Conversions" metric={conversions} delayMs={100} />
        <MetricCard label="Ad spend" metric={adSpend} delayMs={200} />
        <MetricCard label="Top query" metric={topQuery} delayMs={300} />
      </div>
      <button type="button" className="btn-gold mt-4 text-sm" onClick={onViewFullReport}>
        View Full Report
      </button>
    </article>
  );
}
