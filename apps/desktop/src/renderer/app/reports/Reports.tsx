import { useCallback, useEffect, useState } from "react";

import { MarkdownContent } from "../../components/ui/MarkdownContent";
import { friendlyError } from "../../lib/api/client";
import {
  exportReportMarkdown,
  exportReportPdfViaPrint,
  fetchLatestReport,
  fetchReportHistory,
  type ReportDoc,
  type ReportListItem,
} from "../../lib/api/reports-api";

type Props = { profileId: string };

export function Reports({ profileId }: Props) {
  const [report, setReport] = useState<ReportDoc | null>(null);
  const [history, setHistory] = useState<ReportListItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [latest, hist] = await Promise.all([
        fetchLatestReport(profileId),
        fetchReportHistory(profileId),
      ]);
      setReport(latest);
      setHistory(hist);
    } catch (err) {
      setError(friendlyError(err));
    }
  }, [profileId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleExportMd = async (id: string) => {
    const blob = await exportReportMarkdown(id);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `luminara-report-${id}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="flex h-full overflow-hidden">
      <aside className="w-64 shrink-0 overflow-y-auto border-r border-[var(--border)] bg-[var(--bg-secondary)] p-4">
        <h2 className="font-heading text-lg text-[var(--gold)]">History</h2>
        <ul className="mt-3 space-y-2">
          {history.map((h) => (
            <li key={h.id}>
              <button
                type="button"
                className="w-full rounded-lg border border-[var(--border)] bg-[var(--bg-card)] p-3 text-left hover:border-[var(--gold-dim)]"
                onClick={() =>
                  void fetchLatestReport(profileId).then(setReport)
                }
              >
                <p className="font-heading text-sm text-[var(--text-primary)]">
                  {new Date(h.created_at).toLocaleDateString()}
                </p>
                <p className="mt-1 line-clamp-2 font-body text-xs text-[var(--text-muted)]">
                  {h.summary ?? h.report_type}
                </p>
                <button
                  type="button"
                  className="btn-ghost mt-2 text-[10px]"
                  onClick={(e) => {
                    e.stopPropagation();
                    void handleExportMd(h.id);
                  }}
                >
                  Export MD
                </button>
              </button>
            </li>
          ))}
        </ul>
      </aside>

      <div className="flex-1 overflow-y-auto p-8 print:p-4">
        {error && (
          <p className="mb-4 text-sm text-red-300">{error}</p>
        )}
        <div className="mb-4 flex justify-end gap-2 print:hidden">
          <button
            type="button"
            className="btn-ghost text-sm"
            onClick={() => report && void handleExportMd(report.id)}
          >
            Export Markdown
          </button>
          <button type="button" className="btn-gold text-sm" onClick={exportReportPdfViaPrint}>
            Export as PDF
          </button>
        </div>
        {report ? (
          <article className="max-w-3xl">
            <p className="mb-6 text-sm text-[var(--text-muted)]">
              Generated {new Date(report.created_at).toLocaleString()}
            </p>
            <MarkdownContent markdown={report.content_md} />
          </article>
        ) : (
          <p className="text-[var(--text-secondary)]">No report available yet.</p>
        )}
      </div>
    </div>
  );
}
