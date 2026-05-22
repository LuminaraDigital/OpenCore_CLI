import { apiRequest } from "./client";
import { fetchWithFallback } from "./fetch-with-fallback";
import {
  DEMO_HOME,
  DEMO_LEADS,
  DEMO_LUMA,
  DEMO_PROFILE_ID,
  DEMO_WEEK,
} from "../../app/client-portal/client-portal-demo";

export type ClientSession = {
  token: string;
  profileId: string;
  businessName: string;
  email: string;
};

export type PortalHome = typeof DEMO_HOME;

async function authHeaders(): Promise<HeadersInit> {
  const session = await window.luminara.auth.getSession();
  if (!session?.token) return {};
  return { Authorization: `Bearer ${session.token}` };
}

async function portalRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = await authHeaders();
  return apiRequest<T>(path, {
    ...init,
    headers: {
      ...(init?.headers ?? {}),
      ...headers,
    },
  });
}

export function isPortalDemoMode(): boolean {
  if (typeof window === "undefined") return false;
  const params = new URLSearchParams(window.location.search);
  return (
    params.get("portal") === "demo" ||
    localStorage.getItem("luminara_portal_demo") === "1"
  );
}

export async function fetchPortalHome(profileId: string): Promise<PortalHome> {
  if (isPortalDemoMode()) return { ...DEMO_HOME, profile_id: profileId };
  return fetchWithFallback(
    () => portalRequest<PortalHome>("/client-portal/home"),
    DEMO_HOME
  );
}

export async function fetchPortalLumaBalance(profileId: string) {
  if (isPortalDemoMode()) return DEMO_LUMA;
  return fetchWithFallback(
    () => portalRequest<typeof DEMO_LUMA>(`/client-portal/luma/balance`),
    DEMO_LUMA
  );
}

export async function fetchPortalQuests(profileId: string) {
  if (isPortalDemoMode()) return { quests: DEMO_LUMA.quests };
  return fetchWithFallback(
    () => portalRequest<{ quests: typeof DEMO_LUMA.quests }>("/client-portal/luma/quests"),
    { quests: DEMO_LUMA.quests }
  );
}

export async function fetchPortalRewards(profileId: string) {
  if (isPortalDemoMode()) return { rewards: DEMO_LUMA.rewards };
  return fetchWithFallback(
    () => portalRequest<{ rewards: typeof DEMO_LUMA.rewards }>("/client-portal/luma/rewards"),
    { rewards: DEMO_LUMA.rewards }
  );
}

export async function fetchPortalLedger(profileId: string, kind?: string) {
  if (isPortalDemoMode()) return { entries: DEMO_LUMA.ledger };
  const q = kind ? `?kind=${encodeURIComponent(kind)}` : "";
  return fetchWithFallback(
    () => portalRequest<{ entries: typeof DEMO_LUMA.ledger }>(`/client-portal/luma/ledger${q}`),
    { entries: DEMO_LUMA.ledger }
  );
}

export async function redeemReward(rewardKey: string) {
  if (isPortalDemoMode()) return { success: true, balance: DEMO_LUMA.balance - 400 };
  return portalRequest<{ success: boolean; balance?: number }>("/client-portal/luma/redeem", {
    method: "POST",
    body: JSON.stringify({ reward_key: rewardKey }),
  });
}

export async function fetchPortalLeads(_profileId: string) {
  if (isPortalDemoMode()) return DEMO_LEADS;
  return fetchWithFallback(
    async () => {
      const res = await portalRequest<{ leads: typeof DEMO_LEADS }>(
        `/leads?profile_id=${encodeURIComponent(_profileId)}`
      );
      return res.leads ?? DEMO_LEADS;
    },
    DEMO_LEADS
  );
}

export function getDemoWeekData() {
  return DEMO_WEEK;
}

export {
  DEMO_PROFILE_ID,
  DEMO_BUSINESS_NAME,
  DEMO_EMAIL,
} from "../../app/client-portal/client-portal-demo";
