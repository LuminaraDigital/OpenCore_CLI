import { apiRequest } from "./client";

export type BridgeMilestone = {
  id: number;
  label: string;
  complete: boolean;
  progress: { current: number; target: number } | null;
};

export type BridgeProfile = {
  profile_id: string;
  luma_balance: number;
  ldx_allocation: number;
  wallet_bnb: string | null;
  wallet_ton: string | null;
};

export type MigrationSnapshot = {
  snapshot_id: string;
  created_at: string;
  cutoff_date: string;
  total_entities: number;
  total_ldx_to_mint: number;
  snapshot_hash: string;
  chain_verified: boolean;
};

export type SimulationResult = {
  total_transactions: number;
  estimated_gas_bnb: number;
  estimated_gas_usd: number;
  addresses_without_wallet: number;
  simulation_passed: boolean;
  warnings: string[];
};

export type ReadinessResponse = {
  ready_for_migration: boolean;
  checklist: Record<
    string,
    { met: boolean; current: number | boolean; target: number | boolean; placeholder?: boolean }
  >;
  milestones: BridgeMilestone[];
};

export async function fetchBridgeProfile(profileId: string): Promise<BridgeProfile> {
  return apiRequest<BridgeProfile>(`/bridge/profile/${encodeURIComponent(profileId)}`);
}

export async function registerBridgeWallet(
  entityId: string,
  network: "bnb" | "ton",
  walletAddress: string
): Promise<{ entity_id: string; network: string; wallet_address: string }> {
  return apiRequest("/bridge/wallets/register", {
    method: "POST",
    body: JSON.stringify({
      entity_id: entityId,
      network,
      wallet_address: walletAddress,
    }),
  });
}

export async function fetchBridgeReadiness(): Promise<ReadinessResponse> {
  return apiRequest<ReadinessResponse>("/bridge/readiness");
}

export async function generateMigrationSnapshot(): Promise<MigrationSnapshot> {
  return apiRequest<MigrationSnapshot>("/bridge/snapshot/generate", { method: "POST", body: "{}" });
}

export async function verifyMigrationSnapshot(
  snapshotId: string
): Promise<{ snapshot_id: string; verified: boolean }> {
  return apiRequest(`/bridge/snapshot/${snapshotId}/verify`, { method: "POST" });
}

export async function exportMigrationSnapshot(snapshotId: string): Promise<string> {
  const res = await fetch(`http://127.0.0.1:8742/bridge/snapshot/${snapshotId}/export`);
  if (!res.ok) throw new Error("Export failed");
  return res.text();
}

export async function runBridgeSimulation(snapshotId: string): Promise<SimulationResult> {
  return apiRequest<SimulationResult>("/bridge/simulation/run", {
    method: "POST",
    body: JSON.stringify({ snapshot_id: snapshotId }),
  });
}

export async function fetchWalletCoverage(): Promise<{
  total_entities: number;
  registered_any: number;
  unregistered: number;
  unregistered_entity_ids: string[];
}> {
  return apiRequest("/bridge/wallets/status");
}

export async function fetchLdxSpec(): Promise<{ spec: Record<string, unknown>; markdown: string }> {
  return apiRequest("/bridge/spec");
}
