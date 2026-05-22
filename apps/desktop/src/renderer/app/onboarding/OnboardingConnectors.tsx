import { useState } from "react";

import { friendlyError, onboardingApi } from "../../lib/api/onboarding-api";
import { GhostLink, PrimaryButton, SecondaryButton } from "./components/ui";

const CONNECTORS = [
  { id: "ga4", name: "Google Analytics 4", connect: onboardingApi.connectGa4 },
  { id: "google_ads", name: "Google Ads", connect: onboardingApi.connectGoogleAds },
  { id: "gsc", name: "Search Console", connect: onboardingApi.connectGsc },
] as const;

type Props = {
  profileId?: string;
  onSkip: () => void;
  onContinue: () => void;
};

export function OnboardingConnectors({ profileId, onSkip, onContinue }: Props) {
  const [connected, setConnected] = useState<Record<string, boolean>>({});
  const [emailPlatform, setEmailPlatform] = useState("Mailchimp");
  const [emailKey, setEmailKey] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const pid = profileId ?? "default";

  const connectOAuth = async (id: string) => {
    setBusy(id);
    setError(null);
    try {
      const fn = CONNECTORS.find((c) => c.id === id)?.connect;
      const res = await fn!(pid);
      if (!res.auth_url) {
        throw new Error("No OAuth URL returned from backend");
      }
      const redirectUri = res.redirect_uri ?? "http://localhost";
      const flow = await window.luminara.oauth.startFlow({
        authUrl: res.auth_url,
        redirectUri,
        connector: res.connector ?? id,
      });
      if (!flow.success) {
        setError(
          "Google sign-in did not finish. Add redirect URI http://localhost in Google Cloud Console."
        );
        return;
      }
      const result = await onboardingApi.completeOAuthCallback(
        flow.connector ?? id,
        flow.code,
        flow.state,
        pid
      );
      if (!result.success) {
        setError(result.error ?? "Connection failed after sign-in.");
        return;
      }
      setConnected((c) => ({ ...c, [id]: true }));
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(null);
    }
  };

  const connectEmail = async () => {
    setBusy("email");
    try {
      await onboardingApi.connectEmail(pid, emailPlatform, emailKey || undefined);
      setConnected((c) => ({ ...c, email: true }));
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="space-y-6">
      <p className="font-body text-sm text-luminara-muted">
        Optional. For <strong>cold email outreach</strong>, skip this step and use Settings →
        Google &amp; Gmail → app password (no developer setup). Connect below for{" "}
        <strong>Analytics, Ads, and Search Console</strong> (OAuth — technical).
      </p>

      <div className="space-y-3">
        {CONNECTORS.map((c) => (
          <div
            key={c.id}
            className="flex items-center justify-between rounded-xl border border-luminara-border bg-luminara-surface px-4 py-3"
          >
            <span className="font-body text-sm text-white">{c.name}</span>
            {connected[c.id] ? (
              <span className="font-body text-xs text-emerald-400">Connected</span>
            ) : (
              <SecondaryButton
                disabled={busy === c.id}
                onClick={() => void connectOAuth(c.id)}
              >
                Connect
              </SecondaryButton>
            )}
          </div>
        ))}

        <div className="rounded-xl border border-luminara-border bg-luminara-surface p-4">
          <p className="font-body text-sm font-medium text-white">Email platform</p>
          <select
            className="input mt-2"
            value={emailPlatform}
            onChange={(e) => setEmailPlatform(e.target.value)}
          >
            {["Mailchimp", "ActiveCampaign", "HubSpot", "Other"].map(
              (p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              )
            )}
          </select>
          <input
            className="input mt-2"
            type="password"
            placeholder="API key (optional)"
            value={emailKey}
            onChange={(e) => setEmailKey(e.target.value)}
          />
          <SecondaryButton
            className="mt-3"
            disabled={busy === "email"}
            onClick={() => void connectEmail()}
          >
            {connected.email ? "Saved" : "Connect email"}
          </SecondaryButton>
        </div>
      </div>

      {error && (
        <p className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-2 font-body text-sm text-red-200">
          {error}
        </p>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <GhostLink onClick={onSkip}>I&apos;ll connect these later</GhostLink>
        <PrimaryButton onClick={onContinue}>Continue</PrimaryButton>
      </div>
    </div>
  );
}
