import { useCallback, useEffect, useState } from "react";

type Props = { embedded?: boolean };

/** Advanced path: Google Cloud OAuth for Analytics, Ads, GSC, API Gmail. */
export function GoogleOAuthPanel({ embedded }: Props = {}) {
  const [configured, setConfigured] = useState(false);
  const [clientIdMask, setClientIdMask] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    const rows = await window.luminara.secrets.list();
    const id = rows.find((r) => r.envVar === "GOOGLE_OAUTH_CLIENT_ID");
    const secret = rows.find((r) => r.envVar === "GOOGLE_OAUTH_CLIENT_SECRET");
    setConfigured(Boolean(id?.isSet && secret?.isSet));
    setClientIdMask(id?.masked ?? null);
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const importJson = async () => {
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const res = await window.luminara.secrets.importGoogleOAuthJson();
      if (!res.ok) {
        setError(res.error ?? "Import failed");
        return;
      }
      await window.luminara.secrets.syncEnv();
      await window.luminara.backend.restart();
      setMessage("Google OAuth saved. Backend restarted.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Import failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section
      className={
        embedded
          ? "border-t border-[var(--border)] p-6"
          : "luminara-card mt-8 p-6"
      }
    >
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="font-heading text-xl text-[var(--text-primary)]">
          Step 2 — Google OAuth (optional)
        </h2>
        <span className="rounded-full border border-[var(--border)] px-2 py-0.5 text-xs text-[var(--text-muted)]">
          Technical
        </span>
      </div>
      <p className="mt-2 font-body text-sm text-[var(--text-secondary)]">
        For <strong>developers and power users</strong>: connect GA4, Google Ads, and Search Console
        via a Google Cloud Desktop OAuth client. You can also connect Gmail here instead of an app
        password — outreach already works with Step 1 alone.
      </p>

      <div className="mt-4 rounded-xl border border-[var(--gold)]/20 bg-[var(--bg-secondary)] p-4 font-body text-xs text-[var(--text-secondary)]">
        <p className="font-medium text-[var(--text-primary)]">Google Cloud setup</p>
        <ol className="mt-2 list-decimal space-y-1 pl-4">
          <li>
            Create an OAuth 2.0 <strong>Desktop</strong> client in Google Cloud Console.
          </li>
          <li>
            Authorized redirect URI:{" "}
            <code className="text-[var(--gold-light)]">http://localhost</code> (required). Add{" "}
            <code className="text-[var(--gold-light)]">http://127.0.0.1</code> if allowed.
          </li>
          <li>
            Enable APIs: Gmail API, Google Analytics Admin + Data, Search Console API, Google Ads
            API.
          </li>
          <li>Import <code>client_secret_….json</code> below, then Restart backend.</li>
          <li>
            In <strong>API keys</strong>: add Google Ads developer token + customer ID (for Ads
            connector).
          </li>
          <li>
            In <strong>Connectors</strong>: Connect each service (GA4, Ads, GSC, Gmail) and Sync
            all.
          </li>
        </ol>
      </div>

      {!configured && (
        <p className="mt-3 rounded-lg border border-[var(--border)] bg-[var(--bg-secondary)] px-3 py-2 text-sm text-[var(--text-muted)]">
          Not required for outreach if you completed Step 1. Only needed before using Connectors
          for Analytics / Ads / Search Console — otherwise you may see &quot;invalid_client&quot;
          when connecting those services.
        </p>
      )}

      {configured && clientIdMask && (
        <p className="mt-3 font-mono text-xs text-[var(--success)]">
          Configured · Client ID {clientIdMask}
        </p>
      )}

      {error && (
        <p className="mt-3 rounded-lg border border-[var(--danger)]/40 px-3 py-2 text-sm text-red-200">
          {error}
        </p>
      )}
      {message && (
        <p className="mt-3 text-sm text-[var(--success)]">{message}</p>
      )}

      <button
        type="button"
        className="btn-ghost mt-4 border border-[var(--border)]"
        disabled={busy}
        onClick={() => void importJson()}
      >
        {busy ? "Importing…" : configured ? "Re-import OAuth JSON" : "Import OAuth client JSON"}
      </button>
    </section>
  );
}
