import { useCallback, useState } from "react";

import { friendlyError } from "../lib/api/client";
import { connectConnector } from "../lib/api/connectors-dashboard-api";
import { onboardingApi } from "../lib/api/onboarding-api";

export type GoogleConnectorKind = "ga4" | "google_ads" | "gsc" | "gmail";

export function useGoogleConnector(profileId: string) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const connect = useCallback(
    async (connector: GoogleConnectorKind = "ga4") => {
      setBusy(true);
      setError(null);
      try {
        const { auth_url, redirect_uri, state } = await connectConnector(profileId, connector);
        const flow = await window.luminara.oauth.startFlow({
          authUrl: auth_url,
          redirectUri: redirect_uri,
          connector,
        });
        if (flow.success) {
          await onboardingApi.completeOAuthCallback(
            flow.connector ?? connector,
            flow.code,
            flow.state,
            profileId
          );
        }
      } catch (err) {
        setError(friendlyError(err));
      } finally {
        setBusy(false);
      }
    },
    [profileId]
  );

  return { connect, busy, error };
}
