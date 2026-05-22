import { useCallback, useEffect, useState } from "react";

import { apiRequest } from "../../lib/api/client";

type ImapStatus = {
  configured?: boolean;
  ok?: boolean;
  unseen?: number;
  error?: string;
};

type Props = { embedded?: boolean };

/**
 * Recommended path: Gmail + app password (no Google Cloud).
 */
export function GmailAppPasswordPanel({ embedded }: Props = {}) {
  const [address, setAddress] = useState("");
  const [appPassword, setAppPassword] = useState("");
  const [addressSet, setAddressSet] = useState(false);
  const [passwordSet, setPasswordSet] = useState(false);
  const [imapStatus, setImapStatus] = useState<ImapStatus | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    const rows = await window.luminara.secrets.list();
    const addr = rows.find((r) => r.envVar === "LUMINARA_GMAIL_ADDRESS");
    const pass = rows.find((r) => r.envVar === "LUMINARA_GMAIL_APP_PASSWORD");
    setAddressSet(Boolean(addr?.isSet));
    setPasswordSet(Boolean(pass?.isSet));
    if (addr?.masked && !address) {
      setAddress(addr.masked.replace(/••••.*/, "") ? "" : "");
    }
  }, [address]);

  useEffect(() => {
    void load();
  }, [load]);

  const save = async () => {
    const email = address.trim();
    const pwd = appPassword.replace(/\s+/g, "").trim();
    if (!email || !pwd) {
      setError("Enter Gmail address and app password.");
      return;
    }
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      await window.luminara.secrets.set("LUMINARA_GMAIL_ADDRESS", email);
      await window.luminara.secrets.set("LUMINARA_GMAIL_APP_PASSWORD", pwd);
      await window.luminara.secrets.syncEnv();
      await window.luminara.backend.restart();
      setAppPassword("");
      setMessage("Gmail saved. Outreach can send via SMTP and watch replies via IMAP.");
      await load();
      await testConnection();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Save failed");
    } finally {
      setBusy(false);
    }
  };

  const testConnection = async () => {
    setBusy(true);
    setError(null);
    try {
      const res = await apiRequest<ImapStatus>("/connectors/gmail/imap-status");
      setImapStatus(res);
      if (res.ok) {
        setMessage(`IMAP connected · ${res.unseen ?? 0} unread in inbox`);
      } else if (res.configured === false) {
        setError("Save Gmail address and app password first.");
      } else {
        setError(res.error ?? "IMAP connection failed");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Test failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section
      className={
        embedded
          ? "border-t border-[var(--border)] bg-[var(--bg-card)]/40 p-6"
          : "luminara-card mt-8 p-6"
      }
    >
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="font-heading text-xl text-[var(--gold)]">Step 1 — Gmail + app password</h2>
        <span className="rounded-full bg-[var(--gold)]/20 px-2 py-0.5 text-xs text-[var(--gold-light)]">
          Recommended
        </span>
      </div>
      <p className="mt-2 font-body text-sm text-[var(--text-secondary)]">
        Best for <strong>non-technical users</strong> and cold outreach. Enter your work Gmail and a
        Google App password — we handle send (SMTP) and reply detection (IMAP). Works for any
        @gmail.com or Google Workspace address.
      </p>

      <div className="mt-4 rounded-xl border border-[var(--gold)]/20 bg-[var(--bg-secondary)] p-4 font-body text-xs text-[var(--text-secondary)]">
        <p className="font-medium text-[var(--text-primary)]">Setup (once per account)</p>
        <ol className="mt-2 list-decimal space-y-1 pl-4">
          <li>Google Account → Security → 2-Step Verification (required).</li>
          <li>App passwords → create one for &quot;Mail&quot; or &quot;Other (Luminara)&quot;.</li>
          <li>Copy the 16-character password (spaces are optional — we strip them).</li>
          <li>Paste below → Save → Test IMAP → Restart backend if prompted.</li>
        </ol>
        <p className="mt-2 text-[var(--text-muted)]">
          Skip OAuth entirely unless you need Analytics or Ads in the next section.
        </p>
      </div>

      {(addressSet && passwordSet) && (
        <p className="mt-3 font-mono text-xs text-[var(--success)]">
          Gmail app password configured
          {imapStatus?.ok ? ` · IMAP OK` : ""}
        </p>
      )}

      <div className="mt-4 space-y-3">
        <label className="block text-xs text-[var(--text-muted)]">Gmail address</label>
        <input
          type="email"
          className="w-full rounded-lg border border-[var(--border)] bg-[var(--bg-secondary)] px-3 py-2 text-sm"
          placeholder="you@yourdomain.com"
          value={address}
          onChange={(e) => setAddress(e.target.value)}
          autoComplete="username"
        />
        <label className="block text-xs text-[var(--text-muted)]">App password</label>
        <input
          type="password"
          className="w-full rounded-lg border border-[var(--border)] bg-[var(--bg-secondary)] px-3 py-2 text-sm font-mono"
          placeholder="xxxx xxxx xxxx xxxx"
          value={appPassword}
          onChange={(e) => setAppPassword(e.target.value)}
          autoComplete="new-password"
        />
      </div>

      {error && (
        <p className="mt-3 rounded-lg border border-[var(--danger)]/40 px-3 py-2 text-sm text-red-200">
          {error}
        </p>
      )}
      {message && (
        <p className="mt-3 text-sm text-[var(--success)]">{message}</p>
      )}

      <div className="mt-4 flex flex-wrap gap-2">
        <button type="button" className="btn-gold" disabled={busy} onClick={() => void save()}>
          {busy ? "Saving…" : "Save Gmail credentials"}
        </button>
        <button
          type="button"
          className="btn-ghost"
          disabled={busy}
          onClick={() => void testConnection()}
        >
          Test IMAP
        </button>
      </div>
    </section>
  );
}
