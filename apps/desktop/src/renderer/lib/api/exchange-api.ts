import { apiRequest } from "./client";
import { fetchWithFallback } from "./fetch-with-fallback";

export type BenchmarkResult = {
  data_type: string;
  metric_name: string;
  percentile_25: number;
  median: number;
  percentile_75: number;
  sample_size: number;
  trend: string;
  context: string;
  last_updated: string;
};

export type MetricComparison = {
  metric_name: string;
  client_value: number;
  peer_median: number;
  peer_top_25: number;
  gap: number;
  gap_interpretation: string;
};

export type PeerComparison = {
  overall_percentile: number;
  metric_comparisons: MetricComparison[];
  strengths: string[];
  improvement_areas: string[];
  recommended_focus: string;
  industry: string;
  location: string;
  suggested_task_id?: string | null;
};

const DEMO_OVERVIEW = {
  total_records: 128,
  quality: {
    buckets: { excellent: 72, good: 48, fair: 8 },
    avg_qa_score: 0.84,
    total: 128,
  },
  coverage: {
    total_records: 128,
    by_industry: { healthcare: 54, dental: 32, physiotherapy: 28 },
    by_data_type: { cold_email: 60, seo: 30, google_ads: 25, lead_qualification: 13 },
    heatmap: { healthcare: { melbourne: 22, sydney: 18 } },
    coverage_gaps: [{ industry: "legal", location: "perth", count: 2, status: "growing" }],
  },
  most_valuable_data_types: [
    { type: "cold_email", count: 60 },
    { type: "seo", count: 30 },
  ],
  latest_ingestion: [
    {
      id: "ex-1",
      data_type: "cold_email",
      industry: "healthcare",
      location: "melbourne",
      qa_score: 0.88,
      metrics_summary: "reply_rate=0.12",
      created_at: new Date().toISOString(),
    },
  ],
};

const DEMO_PEER: PeerComparison = {
  overall_percentile: 72,
  industry: "healthcare",
  location: "melbourne",
  metric_comparisons: [
    {
      metric_name: "cold_email_reply_rate",
      client_value: 0.083,
      peer_median: 0.061,
      peer_top_25: 0.095,
      gap: 0.022,
      gap_interpretation:
        "Your cold email reply rate is 36% above the median for similar healthcare businesses.",
    },
  ],
  strengths: ["Cold email reply rate (8.3%) beats the peer median."],
  improvement_areas: [],
  recommended_focus: "Keep approving outreach drafts quickly.",
};

export async function fetchExchangeOverview() {
  return fetchWithFallback(
    () => apiRequest<typeof DEMO_OVERVIEW>("/exchange/overview"),
    DEMO_OVERVIEW,
  );
}

export async function fetchExchangeBenchmarks(params: {
  industry?: string;
  location?: string;
  data_type?: string;
}) {
  const q = new URLSearchParams();
  if (params.industry) q.set("industry", params.industry);
  if (params.location) q.set("location", params.location);
  if (params.data_type) q.set("data_type", params.data_type);
  return fetchWithFallback(
    () =>
      apiRequest<{ benchmarks: BenchmarkResult[] }>(`/exchange/benchmarks?${q.toString()}`),
    { benchmarks: [] },
  );
}

export async function fetchPeerComparison(profileId: string) {
  return fetchWithFallback(
    () => apiRequest<PeerComparison>(`/exchange/compare/${encodeURIComponent(profileId)}`),
    { ...DEMO_PEER },
  );
}

export async function fetchExchangeCoverage() {
  return fetchWithFallback(
    () => apiRequest<Record<string, unknown>>("/exchange/coverage"),
    DEMO_OVERVIEW.coverage,
  );
}

export async function fetchExchangeQuality() {
  return fetchWithFallback(
    () => apiRequest<typeof DEMO_OVERVIEW.quality>("/exchange/quality"),
    DEMO_OVERVIEW.quality,
  );
}
