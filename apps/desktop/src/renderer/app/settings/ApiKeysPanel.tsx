import { useCallback, useEffect, useState } from "react";

type ApiKeyRow = {
  id: string;
  label: string;
  envVar: string;
  description: string;
  category: string;
  isSet: boolean;
  masked?: string;
  inputType?: "password" | "text";
  placeholder?: string;
};

const CATEGORY_ORDER = ["google", "email", "analytics", "ai", "ads", "other"] as const;
const HIDDEN_ENV_VARS = new Set([
  "LUMINARA_GMAIL_ADDRESS",
  "LUMINARA_GMAIL_APP_PASSWORD",
]);

const CATEGORY_LABELS: Record<string, string> = {
  google: "Google OAuth & Ads (advanced)",
  email: "Email sending (ESP)",
  analytics: "Research & web",
  ai: "AI models",
  ads: "Paid social",
  other: "Infrastructure",
};

export function ApiKeysPanel() {
  const [rows, setRows] = useState<ApiKeyRow[]>([]);
  const [editing, setEditing] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [saved, setSaved] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const list = await window.luminara.secrets.list();
      setRows(list.filter((r) => !HIDDEN_ENV_VARS.has(r.envVar)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load API keys");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const save = async (envVar: string) => {
    setError(null);
    try {
      await window.luminara.secrets.set(envVar, draft);
      await window.luminara.secrets.syncEnv();
      await window.luminara.backend.restart();
      setEditing(null);
      setDraft("");
      setSaved(envVar);
      setTimeout(() => setSaved(null), 2000);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Save failed");
    }
  };

  const remove = async (envVar: string) => {
    setError(null);
    try {
      await window.luminara.secrets.delete(envVar);
      await window.luminara.secrets.syncEnv();
      await window.luminara.backend.restart();
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Remove failed");
    }
  };

  return (
    <section className="luminara-card mt-8 p-6">
      <h2 className="font-heading text-2xl text-[var(--gold)]">API keys</h2>
      <p className="mt-2 font-body text-sm text-[var(--text-secondary)]">
        Stored encrypted on this computer. Values sync to{" "}
        <code className="text-[var(--gold-light)]">~/.luminara/.env</code> and the backend
        restarts when you save. For Gmail outreach, use <strong>Google &amp; Gmail</strong> above
        (app password). OAuth client IDs here are for Analytics / Ads.
      </p>

      {error && (
        <p className="mt-3 rounded-lg border border-[var(--danger)]/40 bg-[var(--danger)]/10 px-3 py-2 text-sm text-red-200">
          {error}
        </p>
      )}

      <ul className="mt-6 space-y-8">
        {CATEGORY_ORDER.map((cat) => {
          const group = rows.filter((r) => r.category === cat);
          if (group.length === 0) return null;
          return (
            <li key={cat}>
              <h3 className="font-heading text-sm uppercase tracking-wide text-[var(--gold)]">
                {CATEGORY_LABELS[cat] ?? cat}
              </h3>
              <ul className="mt-3 space-y-4">
                {group.map((row) => (
                  <ApiKeyRowEditor
                    key={row.envVar}
                    row={row}
                    isEditing={editing === row.envVar}
                    draft={draft}
                    saved={saved === row.envVar}
                    onEdit={() => {
                      setEditing(row.envVar);
                      setDraft("");
                    }}
                    onCancel={() => {
                      setEditing(null);
                      setDraft("");
                    }}
                    onDraftChange={setDraft}
                    onSave={() => void save(row.envVar)}
                    onRemove={() => void remove(row.envVar)}
                  />
                ))}
              </ul>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

function ApiKeyRowEditor({
  row,
  isEditing,
  draft,
  saved,
  onEdit,
  onCancel,
  onDraftChange,
  onSave,
  onRemove,
}: {
  row: ApiKeyRow;
  isEditing: boolean;
  draft: string;
  saved: boolean;
  onEdit: () => void;
  onCancel: () => void;
  onDraftChange: (v: string) => void;
  onSave: () => void;
  onRemove: () => void;
}) {
  const inputType = row.inputType ?? "password";
  return (
    <li className="rounded-xl border border-[var(--border)] bg-[var(--bg-secondary)] p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h4 className="font-heading text-lg text-[var(--text-primary)]">{row.label}</h4>
          <p className="mt-1 font-body text-xs text-[var(--text-muted)]">{row.description}</p>
          <p className="mt-1 font-mono text-[10px] text-[var(--text-muted)]">{row.envVar}</p>
          {row.isSet && !isEditing && (
            <p className="mt-2 font-mono text-xs text-[var(--gold-light)]">{row.masked}</p>
          )}
        </div>
        <span
          className={`rounded-full px-2 py-0.5 text-[10px] uppercase ${
            row.isSet
              ? "bg-[var(--success)]/20 text-[var(--success)]"
              : "bg-[var(--bg-hover)] text-[var(--text-muted)]"
          }`}
        >
          {row.isSet ? "Saved" : "Not set"}
        </span>
      </div>

      {isEditing ? (
        <div className="mt-3">
          <input
            type={inputType}
            className="input w-full"
            placeholder={row.placeholder ?? `Paste ${row.label}`}
            value={draft}
            autoComplete="off"
            onChange={(e) => onDraftChange(e.target.value)}
          />
          <div className="mt-2 flex gap-2">
            <button type="button" className="btn-gold text-sm" onClick={onSave}>
              Save securely
            </button>
            <button type="button" className="btn-ghost text-sm" onClick={onCancel}>
              Cancel
            </button>
          </div>
        </div>
      ) : (
        <div className="mt-3 flex gap-2">
          <button type="button" className="btn-gold text-sm" onClick={onEdit}>
            {row.isSet ? "Update" : "Add key"}
          </button>
          {row.isSet && (
            <button type="button" className="btn-ghost text-sm" onClick={onRemove}>
              Remove
            </button>
          )}
        </div>
      )}
      {saved && <p className="mt-2 text-xs text-[var(--success)]">Saved — backend restarted</p>}
    </li>
  );
}
