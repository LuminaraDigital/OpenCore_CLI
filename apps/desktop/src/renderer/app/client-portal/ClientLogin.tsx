import { useState } from "react";

import { Logo } from "../../components/branding/Logo";
import { friendlyError } from "../../lib/api/client";
import { DEMO_EMAIL } from "./client-portal-demo";
import "./client-portal.css";

type Props = {
  onSuccess: () => void;
  onDemo: () => void;
};

export function ClientLogin({ onSuccess, onDemo }: Props) {
  const [email, setEmail] = useState(DEMO_EMAIL);
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await window.luminara.auth.login(email, password);
      if (!res.success) {
        setError(res.error ?? "Invalid email or password");
        return;
      }
      onSuccess();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="client-portal-root flex min-h-screen items-center justify-center p-6">
      <form
        onSubmit={(e) => void submit(e)}
        className="w-full max-w-md rounded-2xl border border-[var(--cp-border)] bg-[var(--cp-bg-card)] p-8"
      >
        <Logo variant="full" className="mx-auto h-14 w-14" />
        <h1 className="mt-4 text-center font-heading text-2xl text-[var(--cp-gold-soft)]">
          Welcome to Luminara
        </h1>
        <p className="mt-2 text-center text-sm text-[var(--cp-text-muted)]">
          Sign in to see what your AI team has done for your business.
        </p>

        {error && (
          <p className="mt-4 rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-200">
            {error}
          </p>
        )}

        <label className="mt-6 block text-sm text-[var(--cp-text-muted)]">
          Email
          <input
            type="email"
            className="mt-1 w-full rounded-lg border border-[var(--cp-border)] bg-[var(--cp-bg)] px-3 py-2 text-[var(--cp-text)]"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            required
          />
        </label>
        <label className="mt-4 block text-sm text-[var(--cp-text-muted)]">
          Password
          <input
            type="password"
            className="mt-1 w-full rounded-lg border border-[var(--cp-border)] bg-[var(--cp-bg)] px-3 py-2 text-[var(--cp-text)]"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            required
          />
        </label>

        <button
          type="submit"
          disabled={loading}
          className="client-portal-btn-gold mt-6 w-full"
        >
          {loading ? "Signing in…" : "Sign in"}
        </button>

        <button
          type="button"
          className="client-portal-btn-ghost mt-3 w-full text-sm"
          onClick={onDemo}
        >
          Try demo — Melbourne Allied Health
        </button>

        <p className="mt-4 text-center text-[10px] text-[var(--cp-text-muted)]">
          Demo login: {DEMO_EMAIL} / LuminaraDemo2026!
        </p>
      </form>
    </div>
  );
}
