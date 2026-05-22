/** REST client for the local FastAPI backend (renderer only). */

const API_BASE = "http://127.0.0.1:8742";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${path} ${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<Record<string, unknown>>("/health"),
  healthFull: () => request<Record<string, unknown>>("/health/full"),
  setupStatus: () =>
    request<{ completion_percent: number; checks: Record<string, boolean> }>(
      "/setup/status"
    ),
};
