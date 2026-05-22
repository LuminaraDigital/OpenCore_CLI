import { useCallback, useEffect, useState } from "react";

import {
  addOutreachBlacklist,
  fetchOutreachBlacklist,
  removeOutreachBlacklist,
  type BlacklistState,
} from "../../lib/api/leads-api";

export function OutreachBlacklistPanel() {
  const [bl, setBl] = useState<BlacklistState>({ emails: [], domains: [] });
  const [email, setEmail] = useState("");
  const [domain, setDomain] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setBl(await fetchOutreachBlacklist());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load blacklist");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const onAdd = async () => {
    setBusy(true);
    setError(null);
    try {
      setBl(await addOutreachBlacklist({ email: email || undefined, domain: domain || undefined }));
      setEmail("");
      setDomain("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Add failed");
    } finally {
      setBusy(false);
    }
  };

  const onRemoveEmail = async (e: string) => {
    setBl(await removeOutreachBlacklist({ email: e }));
  };

  const onRemoveDomain = async (d: string) => {
    setBl(await removeOutreachBlacklist({ domain: d }));
  };

  return (
    <section className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-4">
      <h3 className="font-heading text-lg text-[var(--gold)]">Do-not-contact</h3>
      <p className="mt-1 text-xs text-[var(--text-muted)]">
        Global blacklist — follow-ups and tick skip these addresses automatically.
      </p>
      <div className="mt-3 flex flex-wrap gap-2">
        <input
          className="min-w-[12rem] flex-1 rounded-lg border border-[var(--border)] bg-[var(--bg-secondary)] px-3 py-2 text-sm"
          placeholder="email@domain.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <input
          className="min-w-[8rem] flex-1 rounded-lg border border-[var(--border)] bg-[var(--bg-secondary)] px-3 py-2 text-sm"
          placeholder="domain.com"
          value={domain}
          onChange={(e) => setDomain(e.target.value)}
        />
        <button type="button" className="btn-gold text-sm" disabled={busy} onClick={() => void onAdd()}>
          Add
        </button>
      </div>
      {error && <p className="mt-2 text-sm text-red-300">{error}</p>}
      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        <div>
          <p className="text-xs uppercase text-[var(--text-muted)]">Emails ({bl.emails?.length ?? 0})</p>
          <ul className="mt-1 max-h-32 space-y-1 overflow-y-auto text-xs">
            {(bl.emails ?? []).map((e) => (
              <li key={e} className="flex justify-between gap-2">
                <span className="truncate">{e}</span>
                <button type="button" className="text-red-300" onClick={() => void onRemoveEmail(e)}>
                  ×
                </button>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <p className="text-xs uppercase text-[var(--text-muted)]">Domains ({bl.domains?.length ?? 0})</p>
          <ul className="mt-1 max-h-32 space-y-1 overflow-y-auto text-xs">
            {(bl.domains ?? []).map((d) => (
              <li key={d} className="flex justify-between gap-2">
                <span>{d}</span>
                <button type="button" className="text-red-300" onClick={() => void onRemoveDomain(d)}>
                  ×
                </button>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
