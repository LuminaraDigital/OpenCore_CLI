import { useCallback, useEffect, useState } from "react";

import { friendlyError } from "../../lib/api/client";
import {
  fetchEmailHtmlPreview,
  fetchEmailTemplates,
  setLeadEmailTemplate,
  type EmailTemplateInfo,
} from "../../lib/api/leads-api";

type Props = {
  leadId: string;
  initialTemplateId?: string | null;
};

export function EmailHtmlPreview({ leadId, initialTemplateId }: Props) {
  const [templates, setTemplates] = useState<EmailTemplateInfo[]>([]);
  const [templateId, setTemplateId] = useState(initialTemplateId || "outreach_3d");
  const [html, setHtml] = useState<string>("");
  const [subject, setSubject] = useState<string>("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setBusy(true);
    setError(null);
    try {
      const [tpls, preview] = await Promise.all([
        fetchEmailTemplates(),
        fetchEmailHtmlPreview(leadId, templateId),
      ]);
      setTemplates(tpls);
      setHtml(preview.html);
      setSubject(preview.subject || "");
      if (preview.email_template_id) setTemplateId(preview.email_template_id);
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(false);
    }
  }, [leadId, templateId]);

  useEffect(() => {
    void load();
  }, [load]);

  const onTemplateChange = (id: string) => {
    setTemplateId(id);
    void setLeadEmailTemplate(leadId, id)
      .then((res) => {
        setHtml(res.html);
        setSubject(res.subject || "");
      })
      .catch((err) => setError(friendlyError(err)));
  };

  return (
    <div className="mt-4 rounded-lg border border-[var(--border)] bg-[var(--bg-card)]">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border)] px-3 py-2">
        <h3 className="font-heading text-sm text-[var(--gold)]">HTML email preview</h3>
        <div className="flex items-center gap-2">
          <select
            className="input py-1 text-xs"
            value={templateId}
            onChange={(e) => onTemplateChange(e.target.value)}
            disabled={busy}
          >
            {templates.map((t) => (
              <option key={t.id} value={t.id}>
                {t.name}
              </option>
            ))}
          </select>
          <button type="button" className="btn-ghost text-xs" disabled={busy} onClick={() => void load()}>
            Refresh
          </button>
        </div>
      </div>
      {subject && (
        <p className="border-b border-[var(--border)] px-3 py-2 font-mono text-xs text-[var(--text-muted)]">
          Subject: {subject}
        </p>
      )}
      {error && <p className="px-3 py-2 text-xs text-red-300">{error}</p>}
      <div className="max-h-[420px] overflow-auto bg-[#0a0a0a] p-2">
        {html ? (
          <iframe
            title="Email preview"
            srcDoc={html}
            className="h-[400px] w-full rounded border border-[var(--border)] bg-[#0a0a0a]"
            sandbox=""
          />
        ) : (
          <p className="p-4 text-center text-sm text-[var(--text-muted)]">
            Draft an email first to see the branded template.
          </p>
        )}
      </div>
      <p className="px-3 py-2 text-[10px] text-[var(--text-muted)]">
        Hover effects and 3D-style shadows work in Apple Mail, Gmail (web), and Outlook.com. Plain-text
        fallback is sent alongside HTML.
      </p>
    </div>
  );
}
