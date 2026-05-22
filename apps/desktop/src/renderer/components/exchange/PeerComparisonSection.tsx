import { useEffect, useState } from "react";

import {
  fetchPeerComparison,
  type PeerComparison,
} from "../../lib/api/exchange-api";
import "./exchange.css";

type Props = { profileId: string };

function MetricBar({ m }: { m: PeerComparison["metric_comparisons"][0] }) {
  const max = Math.max(m.client_value, m.peer_median, m.peer_top_25, 0.01);
  const clientPct = (m.client_value / max) * 100;
  const medianPct = (m.peer_median / max) * 100;
  const above = m.gap >= 0;
  return (
    <div className="peer-metric-bar">
      <p className="text-sm font-medium text-[var(--cp-text)]">
        {m.metric_name.replace(/_/g, " ")}
      </p>
      <div className="peer-bar-track">
        <div
          className="peer-bar-median"
          style={{ left: `${medianPct}%` }}
          title="Peer median"
        />
        <div
          className={`peer-bar-client ${above ? "peer-bar-client--above" : "peer-bar-client--below"}`}
          style={{ width: `${clientPct}%` }}
        />
      </div>
      <p className={`text-xs mt-1 ${above ? "text-[var(--cp-gold-soft)]" : "text-[var(--warning)]"}`}>
        {m.gap_interpretation}
      </p>
    </div>
  );
}

export function PeerComparisonSection({ profileId }: Props) {
  const [data, setData] = useState<PeerComparison | null>(null);

  useEffect(() => {
    void fetchPeerComparison(profileId).then(setData);
  }, [profileId]);

  if (!data) return null;

  const reply = data.metric_comparisons.find((m) => m.metric_name === "cold_email_reply_rate");

  return (
    <section className="peer-comparison-section mt-8 rounded-xl border border-[var(--cp-border)] bg-[var(--cp-bg-card)] p-5">
      <h2 className="font-heading text-lg text-[var(--cp-gold-soft)]">How you compare</h2>
      <p className="text-sm text-[var(--cp-text-muted)] mt-1 mb-4">
        Benchmarked against similar {data.industry} businesses in {data.location} (anonymised
        cohort, n≥5).
      </p>
      {reply && (
        <p className="text-[var(--cp-text)] mb-4">
          Your cold email reply rate is {(reply.client_value * 100).toFixed(1)}%. Similar{" "}
          {data.industry} businesses average {(reply.peer_median * 100).toFixed(1)}%.
          {reply.gap >= 0 ? " You're performing above average." : " There is room to improve."}
        </p>
      )}
      {data.metric_comparisons.map((m) => (
        <MetricBar key={m.metric_name} m={m} />
      ))}
      {data.improvement_areas[0] && (
        <p className="text-sm mt-4 text-[var(--cp-text-muted)]">
          <strong className="text-[var(--cp-gold-soft)]">Tip:</strong> {data.improvement_areas[0]}
          {data.suggested_task_id && " — your team has a task queued to try this."}
        </p>
      )}
    </section>
  );
}
