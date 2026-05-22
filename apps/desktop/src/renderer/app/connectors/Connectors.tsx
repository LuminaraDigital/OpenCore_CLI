import { useCallback, useEffect, useState } from "react";

import { friendlyError } from "../../lib/api/client";
import { onboardingApi } from "../../lib/api/onboarding-api";
import {
  connectConnector,
  fetchConnectors,
  getConnectorDataPreview,
  revokeConnector,
  syncConnectors,
  type ConnectorCard,
} from "../../lib/api/connectors-dashboard-api";

type Props = { profileId: string };

function statusDot(status: string) {
  if (status === "connected") return "bg-[var(--success)]";
  if (status === "error") return "bg-[var(--danger)]";
  if (status === "demo") return "bg-[var(--warning)]";
  return "bg-[var(--text-muted)]";
}

function statusLabel(status: string) {
  if (status === "connected") return "Connected";
  if (status === "demo") return "Demo data";
  if (status === "pending") return "Pending";
  if (status === "error") return "Error";
  return "Not connected";
}

export function Connectors({ profileId }: Props) {
  const [cards, setCards] = useState<ConnectorCard[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [preview, setPreview] = useState<{
    connector: string;
    data: Record<string, unknown>;
  } | null>(null);
  const [emailKey, setEmailKey] = useState("");

  const load = useCallback(async () => {
    try {
      setCards(await fetchConnectors(profileId));
    } catch (err) {
      setError(friendlyError(err));
    }
  }, [profileId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleConnect = async (connector: string) => {
    if (connector === "email") {
      setBusy(connector);
      try {
        await onboardingApi.connectEmail(profileId, "Mailchimp", emailKey || undefined);
        await load();
      } catch (err) {
        setError(friendlyError(err));
      } finally {
        setBusy(null);
      }
      return;
    }

    setBusy(connector);
    setError(null);
    setSuccess(null);
    try {
      const { auth_url, redirect_uri, state } = await connectConnector(profileId, connector);
      const flow = await window.luminara.oauth.startFlow({
        authUrl: auth_url,
        redirectUri: redirect_uri,
        connector,
      });
      if (!flow.success) {
        setError(
          "Google sign-in did not finish. Complete sign-in in the popup, then wait for it to close. " +
            "In Google Cloud Console, add redirect URI: http://localhost"
        );
        return;
      }
      const result = await onboardingApi.completeOAuthCallback(
        flow.connector ?? connector,
        flow.code,
        flow.state,
        profileId
      );
      if (!result.success) {
        setError(
          result.error ??
            "Connection failed after sign-in. Check Settings → Google account, then try again."
        );
        return;
      }
      await syncConnectors(profileId).catch(() => undefined);
      await load();
      setSuccess(
        `${cards.find((c) => c.connector === connector)?.name ?? connector} connected. Use Sync now to pull data.`
      );
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(null);
    }
  };

  const handleDisconnect = async (connector: string) => {
    setBusy(connector);
    try {
      await revokeConnector(profileId, connector);
      await load();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(null);
    }
  };

  const handleSync = async () => {
    setBusy("sync");
    try {
      await syncConnectors(profileId);
      await load();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="h-full overflow-y-auto p-6">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-heading text-3xl text-[var(--gold)]">Connectors</h1>
          <p className="mt-1 font-body text-sm text-[var(--text-secondary)]">
            Data refreshes every 6 hours into your local cache for offline intelligence.
          </p>
        </div>
        <button
          type="button"
          className="btn-gold"
          disabled={busy === "sync"}
          onClick={() => void handleSync()}
        >
          Sync all now
        </button>
      </div>

      {error && (
        <p className="mb-4 rounded-lg border border-[var(--danger)]/40 px-4 py-2 text-sm text-red-200">
          {error}
        </p>
      )}
      {success && (
        <p className="mb-4 rounded-lg border border-[var(--success)]/40 px-4 py-2 text-sm text-emerald-200">
          {success}
        </p>
      )}

      <div className="mb-4 rounded-lg border border-[var(--border)] bg-[var(--bg-card)] p-4 text-sm text-[var(--text-secondary)]">
        <p>
          <strong className="text-[var(--text-primary)]">Cold outreach (recommended):</strong>{" "}
          Settings → Google &amp; Gmail → <em>Gmail + app password</em> — no OAuth required.
        </p>
        <p className="mt-2">
          <strong className="text-[var(--text-primary)]">Analytics connectors</strong> (GA4, Ads,
          GSC) need Settings → Google OAuth (technical). Optional Resend/SendGrid in API keys.
          Mailchimp below is list analytics only.
        </p>
        <label className="mt-3 block text-xs text-[var(--text-muted)]">
          Mailchimp API key (optional)
        </label>
        <input
          className="input mt-1 max-w-md"
          type="password"
          placeholder="Or set MAILCHIMP_API_KEY in Settings"
          value={emailKey}
          onChange={(e) => setEmailKey(e.target.value)}
        />
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        {cards.map((c) => (
          <div key={c.connector} className="luminara-card p-5">
            <div className="flex items-start gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-[var(--bg-hover)] text-lg text-[var(--gold)]">
                {c.connector === "ga4" && "GA"}
                {c.connector === "google_ads" && "Ads"}
                {c.connector === "gsc" && "GSC"}
                {c.connector === "gmail" && "G"}
                {c.connector === "email" && "✉"}
              </div>
              <div className="flex-1">
                <h2 className="font-heading text-xl text-[var(--text-primary)]">{c.name}</h2>
                <p className="mt-1 flex items-center gap-2 text-sm text-[var(--text-secondary)]">
                  <span className={`h-2 w-2 rounded-full ${statusDot(c.auth_status)}`} />
                  {statusLabel(c.auth_status)}
                </p>
                <p className="mt-1 text-xs text-[var(--text-muted)]">
                  {c.last_sync
                    ? `Last synced ${new Date(c.last_sync).toLocaleString()}`
                    : "Never synced"}
                </p>
              </div>
            </div>
            {c.connector === "gmail" && c.auth_status === "connected" && (
              <p className="mt-2 text-xs text-[var(--success)]">
                Connected via app password (Settings). OAuth Connect is optional.
              </p>
            )}
            <div className="mt-4 flex flex-wrap items-center gap-2">
              {(c.auth_status === "disconnected" || c.auth_status === "pending") &&
                c.connector === "gmail" && (
                  <p className="w-full text-xs text-[var(--text-muted)]">
                    Recommended: Settings → Gmail app password. Or use Connect (OAuth) below.
                  </p>
                )}
              {c.auth_status === "disconnected" || c.auth_status === "pending" ? (
                <button
                  type="button"
                  className={c.connector === "gmail" ? "btn-ghost text-xs" : "btn-gold text-xs"}
                  disabled={busy === c.connector}
                  onClick={() => void handleConnect(c.connector)}
                >
                  {c.connector === "gmail" ? "Connect (OAuth)" : "Connect"}
                </button>
              ) : (
                <button
                  type="button"
                  className="btn-ghost text-xs"
                  disabled={busy === c.connector}
                  onClick={() => void handleDisconnect(c.connector)}
                >
                  Disconnect
                </button>
              )}
              <button
                type="button"
                className="btn-ghost text-xs"
                disabled={busy === "sync" || c.auth_status === "disconnected"}
                onClick={() => void handleSync()}
              >
                Sync now
              </button>
              <button
                type="button"
                className="btn-ghost text-xs"
                onClick={() =>
                  setPreview({
                    connector: c.connector,
                    data: getConnectorDataPreview(c.connector),
                  })
                }
              >
                View Data
              </button>
            </div>
          </div>
        ))}
      </div>

      {preview && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-6"
          onClick={() => setPreview(null)}
        >
          <div
            className="max-h-[80vh] w-full max-w-lg overflow-auto rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-6"
            onClick={(e) => e.stopPropagation()}
          >
            <h3 className="font-heading text-xl text-[var(--gold)]">
              Cached data — {preview.connector}
            </h3>
            <pre className="mt-4 font-mono text-xs text-[var(--text-secondary)]">
              {JSON.stringify(preview.data, null, 2)}
            </pre>
            <button type="button" className="btn-ghost mt-4" onClick={() => setPreview(null)}>
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
