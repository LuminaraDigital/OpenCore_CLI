import { useCallback, useEffect, useState } from "react";

import { friendlyError } from "../../lib/api/client";
import {
  fetchExchangeBenchmarks,
  fetchExchangeOverview,
  fetchExchangeQuality,
  type BenchmarkResult,
} from "../../lib/api/exchange-api";
import "./exchange.css";

export function ExchangeDashboard() {
  const [overview, setOverview] = useState<Awaited<ReturnType<typeof fetchExchangeOverview>> | null>(
    null,
  );
  const [benchmarks, setBenchmarks] = useState<BenchmarkResult[]>([]);
  const [industry, setIndustry] = useState("");
  const [location, setLocation] = useState("");
  const [dataType, setDataType] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [ov, bq, qual] = await Promise.all([
        fetchExchangeOverview(),
        fetchExchangeBenchmarks({
          industry: industry || undefined,
          location: location || undefined,
          data_type: dataType || undefined,
        }),
        fetchExchangeQuality(),
      ]);
      setOverview({ ...ov, quality: qual });
      setBenchmarks(bq.benchmarks);
    } catch (err) {
      setError(friendlyError(err));
    }
  }, [industry, location, dataType]);

  useEffect(() => {
    void load();
  }, [load]);

  if (!overview) {
    return <p className="p-8 text-[var(--text-muted)]">Loading Intelligence Exchange…</p>;
  }

  const qual = overview.quality;

  return (
    <div className="exchange-dashboard">
      <h1 className="font-heading text-3xl text-[var(--gold)] mb-2">Intelligence Exchange</h1>
      <p className="text-sm text-[var(--text-muted)] mb-6">
        Internal anonymised marketing benchmarks — agency tier feeds the client portal.
      </p>
      {error && <p className="text-red-300 text-sm mb-4">{error}</p>}

      <div className="exchange-grid mb-8">
        <div className="exchange-card">
          <p className="text-xs uppercase text-[var(--text-muted)]">Total records</p>
          <p className="font-heading text-3xl text-[var(--gold-light)]">{overview.total_records}</p>
        </div>
        <div className="exchange-card">
          <p className="text-xs uppercase text-[var(--text-muted)]">Avg QA score</p>
          <p className="font-heading text-3xl">{qual.avg_qa_score}</p>
        </div>
        <div className="exchange-card">
          <p className="text-xs uppercase text-[var(--text-muted)]">Excellent (≥0.85)</p>
          <p className="font-heading text-3xl">{qual.buckets.excellent}</p>
        </div>
        <div className="exchange-card">
          <p className="text-xs uppercase text-[var(--text-muted)]">Coverage gaps</p>
          <p className="font-heading text-3xl">{overview.coverage.coverage_gaps?.length ?? 0}</p>
          <p className="text-[10px] text-[var(--text-muted)]">segments still growing</p>
        </div>
      </div>

      <section className="mb-8">
        <h2 className="font-heading text-xl text-[var(--gold)] mb-3">Benchmark explorer</h2>
        <div className="flex flex-wrap gap-2 mb-4">
          <input
            placeholder="Industry"
            className="rounded-lg border border-[var(--border)] bg-[var(--bg-card)] px-3 py-2 text-sm"
            value={industry}
            onChange={(e) => setIndustry(e.target.value)}
          />
          <input
            placeholder="Location (city)"
            className="rounded-lg border border-[var(--border)] bg-[var(--bg-card)] px-3 py-2 text-sm"
            value={location}
            onChange={(e) => setLocation(e.target.value)}
          />
          <select
            className="rounded-lg border border-[var(--border)] bg-[var(--bg-card)] px-3 py-2 text-sm"
            value={dataType}
            onChange={(e) => setDataType(e.target.value)}
          >
            <option value="">All types</option>
            <option value="cold_email">Cold email</option>
            <option value="seo">SEO</option>
            <option value="google_ads">Google Ads</option>
            <option value="lead_qualification">Lead qualification</option>
          </select>
          <button type="button" className="btn-gold text-sm" onClick={() => void load()}>
            Apply filters
          </button>
        </div>
        {benchmarks.length === 0 ? (
          <p className="text-sm text-[var(--text-muted)]">
            Not enough data yet for this filter combination. Build your client base.
          </p>
        ) : (
          <div className="grid gap-3 md:grid-cols-2">
            {benchmarks.map((b) => (
              <div key={b.metric_name} className="exchange-card">
                <p className="text-xs text-[var(--gold)]">{b.metric_name}</p>
                <p className="font-heading text-2xl mt-1">
                  {b.median.toFixed(3)} <span className="text-sm font-body text-[var(--text-muted)]">median</span>
                </p>
                <p className="text-xs text-[var(--text-muted)] mt-1">
                  P25–P75: {b.percentile_25.toFixed(3)} – {b.percentile_75.toFixed(3)} · n={b.sample_size} ·{" "}
                  {b.trend}
                </p>
                <p className="text-sm mt-2">{b.context}</p>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="mb-8">
        <h2 className="font-heading text-xl text-[var(--gold)] mb-3">Latest ingestion</h2>
        <ul className="space-y-2 text-sm">
          {overview.latest_ingestion.map((r) => (
            <li
              key={r.id}
              className="flex justify-between rounded-lg border border-[var(--border)] px-4 py-2"
            >
              <span>
                {r.data_type} · {r.industry} · {r.location}
              </span>
              <span className="text-[var(--text-muted)]">QA {r.qa_score}</span>
            </li>
          ))}
        </ul>
      </section>

      <section>
        <h2 className="font-heading text-xl text-[var(--gold)] mb-3">Coverage heatmap (sample)</h2>
        <pre className="text-xs rounded-lg bg-[var(--bg-card)] border border-[var(--border)] p-4 overflow-auto">
          {JSON.stringify(overview.coverage.heatmap, null, 2)}
        </pre>
      </section>
    </div>
  );
}
