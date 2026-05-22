import { useCallback, useEffect, useState } from "react";

import { fetchWithFallback } from "../../lib/api/fetch-with-fallback";
import { apiRequest } from "../../lib/api/client";
import {
  generateProvenanceReport,
  provenanceReportDownloadUrl,
  verifyProvenanceChain,
} from "../../lib/api/provenance-api";
import { fetchConnectors } from "../../lib/api/connectors-dashboard-api";

type Props = { profileId: string; businessName: string };

export function ClientSettings({ profileId, businessName }: Props) {
  const [dna, setDna] = useState<Record<string, unknown> | null>(null);
  const [connectors, setConnectors] = useState<
    Array<{ connector_id?: string; id?: string; name: string; auth_status: string }>
  >([]);
  const [autoReports, setAutoReports] = useState(false);
  const [approveEmails, setApproveEmails] = useState(true);
  const [proveResult, setProveResult] = useState<string | null>(null);
  const [dnaPct, setDnaPct] = useState(72);

  const load = useCallback(async () => {
    const dnaRes = await fetchWithFallback(
      () => apiRequest<{ data: Record<string, unknown> }>(`/business-dna/${profileId}`),
      { data: { business_name: businessName } }
    );
    setDna(dnaRes.data ?? {});
    const conn = await fetchConnectors(profileId);
    setConnectors(conn);
    const fields = ["business_name", "industry", "location", "website", "icp_summary"];
    const filled = fields.filter((f) => dnaRes.data?.[f]).length;
    setDnaPct(Math.round((filled / fields.length) * 100));
  }, [profileId, businessName]);

  useEffect(() => {
    void load();
  }, [load]);

  const verifyChain = async () => {
    const r = await verifyProvenanceChain(profileId);
    setProveResult(r.valid ? `✓ ${r.message}` : `✗ ${r.message}`);
  };

  const downloadProvenance = async () => {
    const end = new Date();
    const start = new Date();
    start.setDate(start.getDate() - 30);
    await generateProvenanceReport(
      profileId,
      start.toISOString().slice(0, 10),
      end.toISOString().slice(0, 10)
    );
    window.open(provenanceReportDownloadUrl(profileId), "_blank");
  };

  return (
    <div className="space-y-10 max-w-2xl">
      <h1 className="font-heading text-2xl text-[var(--cp-gold-soft)]">Settings</h1>

      <section>
        <h2 className="font-heading text-lg mb-2">Business profile</h2>
        <p className="text-sm text-[var(--cp-text-muted)] mb-2">
          Your business profile is {dnaPct}% complete. Complete it to earn +100 LUMA.
        </p>
        <div className="h-2 rounded-full bg-[var(--cp-border)] mb-4">
          <div className="h-full rounded-full bg-[var(--cp-gold)]" style={{ width: `${dnaPct}%` }} />
        </div>
        {dna && (
          <ul className="text-sm space-y-1 text-[var(--cp-text-muted)]">
            <li>Name: {(dna.business_name as string) ?? businessName}</li>
            <li>Industry: {(dna.industry as string) ?? "—"}</li>
            <li>Location: {(dna.location as string) ?? "—"}</li>
          </ul>
        )}
        <button type="button" className="client-portal-btn-ghost text-sm mt-3">
          Edit profile
        </button>
      </section>

      <section>
        <h2 className="font-heading text-lg mb-3">Connected tools</h2>
        <div className="space-y-2">
          {connectors.map((c) => (
            <div
              key={c.connector_id ?? c.id ?? c.name}
              className="flex items-center justify-between rounded-lg border border-[var(--cp-border)] px-4 py-3"
            >
              <span>{c.name}</span>
              <button type="button" className="client-portal-btn-ghost text-xs">
                {c.auth_status === "connected" ? "Reconnect" : "Connect"}
              </button>
            </div>
          ))}
          {connectors.length === 0 &&
            ["Google Analytics 4", "Google Ads", "Search Console", "Email"].map((name) => (
              <div
                key={name}
                className="flex items-center justify-between rounded-lg border border-[var(--cp-border)] px-4 py-3"
              >
                <span>{name}</span>
                <button type="button" className="client-portal-btn-gold text-xs">
                  Connect
                </button>
              </div>
            ))}
        </div>
      </section>

      <section>
        <h2 className="font-heading text-lg mb-3">Approval preferences</h2>
        <label className="flex items-center gap-2 text-sm mb-2">
          <input
            type="checkbox"
            checked={autoReports}
            onChange={(e) => setAutoReports(e.target.checked)}
          />
          Auto-approve weekly reports
        </label>
        <label className="flex items-center gap-2 text-sm mb-2">
          <input
            type="checkbox"
            checked={approveEmails}
            onChange={(e) => setApproveEmails(e.target.checked)}
          />
          Require approval before sending emails
        </label>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" defaultChecked />
          Email me when something needs review
        </label>
      </section>

      <section>
        <h2 className="font-heading text-lg mb-3">Provenance</h2>
        <p className="text-sm text-[var(--cp-text-muted)] mb-3">
          Cryptographically verifiable record of work your AI team performed.
        </p>
        <div className="flex flex-wrap gap-2">
          <button type="button" className="client-portal-btn-gold text-sm" onClick={() => void downloadProvenance()}>
            Download provenance report
          </button>
          <button type="button" className="client-portal-btn-ghost text-sm" onClick={() => void verifyChain()}>
            Verify my data chain
          </button>
        </div>
        {proveResult && <p className="mt-2 text-sm">{proveResult}</p>}
      </section>

      <section>
        <h2 className="font-heading text-lg mb-2">Account</h2>
        <p className="text-sm text-[var(--cp-text-muted)]">Plan: Growth (billing coming soon)</p>
        <p className="text-sm text-[var(--cp-gold-soft)] mt-1">★ Founding client</p>
      </section>
    </div>
  );
}
