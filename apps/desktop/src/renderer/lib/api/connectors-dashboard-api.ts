import { apiRequest } from "./client";
import { fetchWithFallback } from "./fetch-with-fallback";
import { isDemoEnabled } from "./honest-mode";
import { MOCK_CONNECTORS, MOCK_CONNECTOR_DATA } from "./mock-data";
import { onboardingApi } from "./onboarding-api";

export type ConnectorCard = {
  connector: string;
  name: string;
  auth_status: string;
  last_sync: string | null;
  using_fixture?: boolean;
};

const NAMES: Record<string, string> = {
  ga4: "Google Analytics 4",
  google_ads: "Google Ads",
  gsc: "Search Console",
  gmail: "Gmail",
  email: "Mailchimp / Email",
};

export async function fetchConnectors(profileId: string): Promise<ConnectorCard[]> {
  return fetchWithFallback(
    async () => {
      const res = await onboardingApi.getConnectorStatus(profileId);
      return (res.connectors ?? []).map((c) => ({
        connector: c.connector,
        name: NAMES[c.connector] ?? c.connector,
        auth_status: c.auth_status,
        last_sync: c.last_sync,
        using_fixture: (c as { using_fixture?: boolean }).using_fixture,
      }));
    },
    isDemoEnabled() ? MOCK_CONNECTORS : []
  );
}

export async function syncConnectors(profileId: string): Promise<void> {
  await apiRequest("/connectors/sync", {
    method: "POST",
    body: JSON.stringify({ profile_id: profileId }),
  });
}

export function getConnectorDataPreview(connector: string): Record<string, unknown> {
  if (isDemoEnabled()) {
    return MOCK_CONNECTOR_DATA[connector] ?? { message: "No cached data yet" };
  }
  return { message: "Connect and sync this source to see live metrics." };
}

export async function connectConnector(
  profileId: string,
  connector: string
): Promise<{ auth_url: string; redirect_uri: string; state: string }> {
  const map: Record<string, (pid: string) => Promise<{ auth_url?: string; redirect_uri?: string; state?: string }>> = {
    ga4: onboardingApi.connectGa4,
    google_ads: onboardingApi.connectGoogleAds,
    gsc: onboardingApi.connectGsc,
    gmail: (pid) => apiRequest("/connectors/gmail/connect", {
      method: "POST",
      body: JSON.stringify({ profile_id: pid }),
    }),
  };
  const fn = map[connector];
  if (!fn) throw new Error("Use email API key flow for email");
  const res = await fn(profileId);
  if (!res.auth_url) throw new Error("No OAuth URL");
  return {
    auth_url: res.auth_url,
    redirect_uri: res.redirect_uri ?? "http://localhost",
    state: res.state ?? "",
  };
}

export async function revokeConnector(profileId: string, connector: string): Promise<void> {
  await apiRequest(
    `/connectors/${encodeURIComponent(connector)}?profile_id=${encodeURIComponent(profileId)}`,
    { method: "DELETE" }
  );
}
