import { apiRequest } from "./client";
import { fetchWithFallback } from "./fetch-with-fallback";
import { isDemoEnabled } from "./honest-mode";
import { MOCK_REPORT_HISTORY, MOCK_REPORT_MD } from "./mock-data";

export type ReportDoc = {
  id: string;
  profile_id: string;
  content_md: string;
  created_at: string;
  report_type?: string;
};

export type ReportListItem = {
  id: string;
  profile_id: string;
  report_type: string;
  created_at: string;
  summary?: string;
};

const emptyReport = (profileId: string): ReportDoc => ({
  id: "",
  profile_id: profileId,
  content_md: "",
  created_at: "",
  report_type: "weekly_intel",
});

export async function fetchLatestReport(profileId: string): Promise<ReportDoc> {
  return fetchWithFallback(
    async () => {
      try {
        return await apiRequest<ReportDoc>(
          `/intelligence/latest-report?profile_id=${encodeURIComponent(profileId)}`
        );
      } catch {
        return await apiRequest<ReportDoc>(
          `/reports/weekly?profile_id=${encodeURIComponent(profileId)}`
        );
      }
    },
    isDemoEnabled()
      ? {
          id: "mock-report",
          profile_id: profileId,
          content_md: MOCK_REPORT_MD,
          created_at: new Date().toISOString(),
          report_type: "weekly_intel",
        }
      : emptyReport(profileId)
  );
}

export async function fetchReportById(reportId: string): Promise<ReportDoc | null> {
  if (isDemoEnabled() && reportId === "mock-report") {
    return {
      id: reportId,
      profile_id: "default",
      content_md: MOCK_REPORT_MD,
      created_at: new Date().toISOString(),
    };
  }
  try {
    const history = await fetchReportHistory();
    const item = history.find((r) => r.id === reportId);
    if (!item) return null;
    return fetchLatestReport(item.profile_id);
  } catch {
    return null;
  }
}

export async function fetchReportHistory(profileId?: string): Promise<ReportListItem[]> {
  const q = profileId ? `?profile_id=${encodeURIComponent(profileId)}` : "";
  return fetchWithFallback(
    async () => {
      const res = await apiRequest<{ reports: ReportListItem[] }>(`/reports/history${q}`);
      const rows = res.reports ?? [];
      return rows.map((r) => ({
        ...r,
        summary: `Weekly intelligence · ${new Date(r.created_at).toLocaleDateString()}`,
      }));
    },
    isDemoEnabled() ? MOCK_REPORT_HISTORY : []
  );
}

export async function exportReportMarkdown(reportId: string): Promise<Blob> {
  const res = await fetch(
    `http://127.0.0.1:8742/reports/${encodeURIComponent(reportId)}/export?format=markdown`
  );
  if (!res.ok) {
    const doc = await fetchReportById(reportId);
    const text = doc?.content_md?.trim()
      ? doc.content_md
      : "# No report yet\n\nRun weekly intelligence after connecting your marketing tools.";
    return new Blob([text], { type: "text/markdown" });
  }
  const text = await res.text();
  return new Blob([text], { type: "text/markdown" });
}

export function exportReportPdfViaPrint(): void {
  window.print();
}
