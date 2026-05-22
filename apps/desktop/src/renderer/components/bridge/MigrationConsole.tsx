import { useCallback, useEffect, useState } from "react";

import { friendlyError } from "../../lib/api/client";
import {
  exportMigrationSnapshot,
  fetchWalletCoverage,
  generateMigrationSnapshot,
  runBridgeSimulation,
  verifyMigrationSnapshot,
  fetchBridgeReadiness,
  type MigrationSnapshot,
  type ReadinessResponse,
  type SimulationResult,
} from "../../lib/api/bridge-api";
import "./bridge.css";

export function MigrationConsole() {
  const [snapshot, setSnapshot] = useState<MigrationSnapshot | null>(null);
  const [verifyOk, setVerifyOk] = useState<boolean | null>(null);
  const [simulation, setSimulation] = useState<SimulationResult | null>(null);
  const [readiness, setReadiness] = useState<ReadinessResponse | null>(null);
  const [coverage, setCoverage] = useState<{
    total_entities: number;
    registered_any: number;
    unregistered: number;
    unregistered_entity_ids: string[];
  } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  const loadMeta = useCallback(async () => {
    try {
      const [r, c] = await Promise.all([fetchBridgeReadiness(), fetchWalletCoverage()]);
      setReadiness(r);
      setCoverage(c);
    } catch (err) {
      setError(friendlyError(err));
    }
  }, []);

  useEffect(() => {
    void loadMeta();
  }, [loadMeta]);

  const onGenerate = async () => {
    setBusy("snap");
    setError(null);
    setVerifyOk(null);
    setSimulation(null);
    try {
      const s = await generateMigrationSnapshot();
      setSnapshot(s);
      await loadMeta();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(null);
    }
  };

  const onVerify = async () => {
    if (!snapshot) return;
    setBusy("verify");
    try {
      const r = await verifyMigrationSnapshot(snapshot.snapshot_id);
      setVerifyOk(r.verified);
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(null);
    }
  };

  const onExport = async () => {
    if (!snapshot) return;
    setBusy("export");
    try {
      const csv = await exportMigrationSnapshot(snapshot.snapshot_id);
      const blob = new Blob([csv], { type: "text/csv" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `ldx-migration-${snapshot.snapshot_id}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(null);
    }
  };

  const onSimulate = async () => {
    if (!snapshot) return;
    setBusy("sim");
    try {
      const r = await runBridgeSimulation(snapshot.snapshot_id);
      setSimulation(r);
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(null);
    }
  };

  const covPct =
    coverage && coverage.total_entities > 0
      ? Math.round((coverage.registered_any / coverage.total_entities) * 100)
      : 0;

  return (
    <div className="migration-console luminara-card p-6 mt-8">
      <h2 className="font-heading text-2xl text-[var(--gold)]">LDX Migration Console</h2>
      <p className="text-sm text-[var(--text-muted)] mb-4">
        Internal only — dry-run migration before mainnet launch.
      </p>
      {error && <p className="text-red-300 text-sm mb-4">{error}</p>}

      <section>
        <h3 className="font-heading text-lg mb-3">Snapshot</h3>
        <div className="flex flex-wrap gap-2 mb-4">
          <button type="button" className="btn-gold" disabled={!!busy} onClick={() => void onGenerate()}>
            {busy === "snap" ? "Generating…" : "Generate Migration Snapshot"}
          </button>
          <button
            type="button"
            className="btn-ghost"
            disabled={!snapshot || !!busy}
            onClick={() => void onVerify()}
          >
            Verify Snapshot
          </button>
          <button
            type="button"
            className="btn-ghost"
            disabled={!snapshot || !!busy}
            onClick={() => void onExport()}
          >
            Export CSV
          </button>
        </div>
        {snapshot && (
          <ul className="text-sm space-y-1 font-mono">
            <li>Entities: {snapshot.total_entities}</li>
            <li>Total LDX to mint: {snapshot.total_ldx_to_mint.toLocaleString()}</li>
            <li className="break-all">Hash: {snapshot.snapshot_hash}</li>
            <li>Chain verified at snapshot: {snapshot.chain_verified ? "yes" : "no"}</li>
            {verifyOk !== null && (
              <li className={verifyOk ? "text-[var(--success)]" : "text-red-300"}>
                Verification: {verifyOk ? "PASS" : "FAIL"}
              </li>
            )}
          </ul>
        )}
      </section>

      <section>
        <h3 className="font-heading text-lg mb-3 mt-6">Simulation</h3>
        <button
          type="button"
          className="btn-gold mb-3"
          disabled={!snapshot || !!busy}
          onClick={() => void onSimulate()}
        >
          {busy === "sim" ? "Running…" : "Run Dry Run"}
        </button>
        {simulation && (
          <ul className="text-sm space-y-1">
            <li>Transactions: {simulation.total_transactions}</li>
            <li>
              Gas: {simulation.estimated_gas_bnb} BNB (~${simulation.estimated_gas_usd} USD)
            </li>
            <li>Without wallet: {simulation.addresses_without_wallet}</li>
            <li className={simulation.simulation_passed ? "text-[var(--success)]" : "text-red-300"}>
              {simulation.simulation_passed ? "Simulation passed" : "Simulation needs attention"}
            </li>
            {simulation.warnings.map((w) => (
              <li key={w} className="text-[var(--warning)]">
                {w}
              </li>
            ))}
          </ul>
        )}
      </section>

      <section>
        <h3 className="font-heading text-lg mb-3 mt-6">Wallet coverage</h3>
        {coverage && (
          <>
            <p className="text-sm mb-2">
              {coverage.registered_any} / {coverage.total_entities} entities registered ({covPct}%)
            </p>
            <div className="ldx-milestone-bar max-w-md mb-3">
              <div className="ldx-milestone-bar-fill" style={{ width: `${covPct}%` }} />
            </div>
            {coverage.unregistered > 0 && (
              <div>
                <p className="text-xs text-[var(--text-muted)] mb-2">
                  Unregistered (anonymised):
                </p>
                <ul className="text-xs font-mono max-h-32 overflow-y-auto">
                  {coverage.unregistered_entity_ids.map((id) => (
                    <li key={id}>{id}</li>
                  ))}
                </ul>
              </div>
            )}
          </>
        )}
      </section>

      <section>
        <h3 className="font-heading text-lg mb-3 mt-6">Readiness checklist</h3>
        {readiness && (
          <div>
            {Object.entries(readiness.checklist).map(([key, item]) => (
              <div key={key} className="check-row">
                <span>{item.met ? "✓" : "✗"}</span>
                <span>
                  {key.replace(/_/g, " ")}
                  {typeof item.current === "number" && typeof item.target === "number"
                    ? ` (${item.current}/${item.target})`
                    : ""}
                  {item.placeholder ? " (placeholder)" : ""}
                </span>
              </div>
            ))}
            <p className="mt-3 text-sm">
              Ready for migration:{" "}
              <strong>{readiness.ready_for_migration ? "Yes" : "Not yet"}</strong>
            </p>
          </div>
        )}
      </section>
    </div>
  );
}
