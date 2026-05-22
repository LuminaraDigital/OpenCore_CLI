import { useCallback, useState } from "react";

import { fetchCampaignPreview, type CampaignPreviewResult } from "../../lib/api/leads-api";

type Props = {
  profileId: string;
  templates: Array<{ id: string; name: string; source?: string }>;
};

export function CampaignSchedulePreview({ profileId, templates }: Props) {
  const [templateId, setTemplateId] = useState(templates[0]?.id ?? "legal");
  const [preview, setPreview] = useState<CampaignPreviewResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runPreview = useCallback(async () => {
    if (!templateId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetchCampaignPreview(profileId, templateId);
      setPreview(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Preview failed");
      setPreview(null);
    } finally {
      setLoading(false);
    }
  }, [profileId, templateId]);

  return (
    <section className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-4">
      <h3 className="font-heading text-lg text-[var(--gold)]">Schedule preview</h3>
      <p className="mt-1 text-xs text-[var(--text-muted)]">
        Eager send timeline before you activate — send window, gaps, and per-lead timezone.
      </p>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <select
          className="rounded-lg border border-[var(--border)] bg-[var(--bg-secondary)] px-3 py-2 text-sm"
          value={templateId}
          onChange={(e) => setTemplateId(e.target.value)}
        >
          {templates.map((t) => (
            <option key={t.id} value={t.id}>
              {t.name}
              {t.source === "yaml" ? " (YAML)" : ""}
            </option>
          ))}
        </select>
        <button type="button" className="btn-gold text-sm" disabled={loading} onClick={() => void runPreview()}>
          {loading ? "Loading…" : "Preview timeline"}
        </button>
      </div>
      {error && <p className="mt-2 text-sm text-red-300">{error}</p>}
      {preview && (
        <div className="mt-4 space-y-3 text-sm">
          <p className="text-[var(--text-secondary)]">
            <strong>{preview.lead_count}</strong> leads ·{" "}
            <strong>{preview.total_scheduled_steps}</strong> scheduled steps (showing{" "}
            {preview.preview_count})
          </p>
          {(preview.previews ?? []).map((row) => (
            <div
              key={row.lead_id}
              className="rounded-lg border border-[var(--border)]/60 bg-[var(--bg-secondary)] p-3"
            >
              <p className="font-medium text-[var(--text-primary)]">{row.business_name}</p>
              <ul className="mt-2 space-y-1 font-mono text-xs text-[var(--text-muted)]">
                {(row.steps ?? []).map((s) => (
                  <li key={`${row.lead_id}-${s.index}`}>
                    Step {s.index}: {s.send_at?.slice(0, 16).replace("T", " ")} — {s.subject}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
