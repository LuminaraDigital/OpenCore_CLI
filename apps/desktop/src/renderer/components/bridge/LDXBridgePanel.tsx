import { useCallback, useEffect, useState } from "react";

import { friendlyError } from "../../lib/api/client";
import {
  fetchBridgeProfile,
  fetchBridgeReadiness,
  registerBridgeWallet,
  type BridgeMilestone,
  type BridgeProfile,
} from "../../lib/api/bridge-api";
import "./bridge.css";

type Props = {
  profileId: string;
};

function truncateAddr(addr: string): string {
  if (addr.length <= 14) return addr;
  return `${addr.slice(0, 6)}…${addr.slice(-4)}`;
}

export function LDXBridgePanel({ profileId }: Props) {
  const [profile, setProfile] = useState<BridgeProfile | null>(null);
  const [milestones, setMilestones] = useState<BridgeMilestone[]>([]);
  const [network, setNetwork] = useState<"bnb" | "ton">("bnb");
  const [walletInput, setWalletInput] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [p, r] = await Promise.all([
        fetchBridgeProfile(profileId),
        fetchBridgeReadiness(),
      ]);
      setProfile(p);
      setMilestones(r.milestones);
    } catch (err) {
      setError(friendlyError(err));
    }
  }, [profileId]);

  useEffect(() => {
    void load();
  }, [load]);

  if (!profile || profile.luma_balance <= 0) {
    return null;
  }

  const registered = network === "bnb" ? profile.wallet_bnb : profile.wallet_ton;
  const otherRegistered = network === "bnb" ? profile.wallet_ton : profile.wallet_bnb;
  const balance = profile.luma_balance;

  const onRegister = async () => {
    setBusy(true);
    setError(null);
    try {
      await registerBridgeWallet(profileId, network, walletInput.trim());
      setEditing(false);
      setWalletInput("");
      await load();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="ldx-bridge-panel luminara-card p-6">
      <h2 className="font-heading text-2xl text-[var(--gold)]">LDX Token</h2>

      <section className="mt-6">
        <h3 className="text-sm uppercase text-[var(--text-muted)] mb-2">Your token allocation</h3>
        <p className="text-[var(--text-secondary)] mb-4">
          Your LUMA Credits will become LDX tokens
        </p>
        <div className="ldx-allocation-row">
          <div className="text-center">
            <p className="ldx-balance-num">{balance.toLocaleString()}</p>
            <p className="text-xs uppercase text-[var(--text-muted)]">LUMA Credits</p>
          </div>
          <span className="ldx-arrow" aria-hidden>
            →
          </span>
          <div className="text-center">
            <p className="ldx-balance-num">{balance.toLocaleString()}</p>
            <p className="text-xs uppercase text-[var(--text-muted)]">LDX tokens</p>
          </div>
        </div>
        <p className="text-sm text-center text-[var(--text-muted)]">
          When Luminara launches the LDX token, your credits convert automatically.
        </p>
      </section>

      <section className="mt-8">
        <h3 className="font-heading text-lg text-[var(--gold)] mb-2">Register your wallet</h3>
        <p className="text-sm text-[var(--text-muted)] mb-4">
          Register a wallet to receive your tokens when we launch
        </p>
        {error && <p className="text-red-300 text-sm mb-2">{error}</p>}

        {registered && !editing ? (
          <div className="space-y-2">
            <p className="font-mono text-sm">{truncateAddr(registered)}</p>
            <p className="text-[var(--success)] text-sm">Registered ✓</p>
            <button type="button" className="btn-ghost text-sm" onClick={() => setEditing(true)}>
              Change wallet
            </button>
          </div>
        ) : (
          <div className="space-y-3">
            <div className="flex gap-2">
              <button
                type="button"
                className={network === "bnb" ? "btn-gold" : "btn-ghost"}
                onClick={() => setNetwork("bnb")}
              >
                BNB Chain
              </button>
              <button
                type="button"
                className={network === "ton" ? "btn-gold" : "btn-ghost"}
                onClick={() => setNetwork("ton")}
              >
                TON
              </button>
            </div>
            {otherRegistered && (
              <p className="text-xs text-[var(--text-muted)]">
                Also registered on {network === "bnb" ? "TON" : "BNB"}:{" "}
                {truncateAddr(otherRegistered)}
              </p>
            )}
            <input
              className="w-full rounded border border-[var(--border)] bg-black/30 px-3 py-2 font-mono text-sm"
              placeholder={network === "bnb" ? "0x…" : "UQ…"}
              value={walletInput}
              onChange={(e) => setWalletInput(e.target.value)}
            />
            <button
              type="button"
              className="btn-gold"
              disabled={busy || !walletInput.trim()}
              onClick={() => void onRegister()}
            >
              Register
            </button>
          </div>
        )}
      </section>

      <section className="mt-8">
        <h3 className="font-heading text-lg text-[var(--gold)] mb-3">Migration status</h3>
        {milestones.map((m) => (
          <div key={m.id} className="ldx-milestone">
            <span>{m.complete ? "✓" : "○"}</span>
            <div className="flex-1">
              <p className={m.complete ? "text-[var(--text-primary)]" : "text-[var(--text-muted)]"}>
                Phase {m.id}: {m.label}
              </p>
              {m.progress && !m.complete && (
                <div className="flex items-center gap-2 mt-1">
                  <div className="ldx-milestone-bar">
                    <div
                      className="ldx-milestone-bar-fill"
                      style={{
                        width: `${Math.min(100, (m.progress.current / m.progress.target) * 100)}%`,
                      }}
                    />
                  </div>
                  <span className="text-xs text-[var(--text-muted)]">
                    {m.progress.current}/{m.progress.target}
                  </span>
                </div>
              )}
            </div>
          </div>
        ))}
      </section>

      <section className="mt-8">
        <h3 className="font-heading text-lg text-[var(--gold)] mb-2">What LDX will do</h3>
        <div className="ldx-utility-grid">
          <div className="ldx-utility-card">
            <p className="text-lg mb-1">🔓</p>
            <p className="font-heading text-[var(--gold-light)]">Platform Access</p>
            <p className="text-sm text-[var(--text-muted)]">
              Use LDX to unlock premium Luminara features
            </p>
          </div>
          <div className="ldx-utility-card">
            <p className="text-lg mb-1">⚡</p>
            <p className="font-heading text-[var(--gold-light)]">Priority Queue</p>
            <p className="text-sm text-[var(--text-muted)]">
              Stake LDX for priority agent time
            </p>
          </div>
          <div className="ldx-utility-card">
            <p className="text-lg mb-1">🗳️</p>
            <p className="font-heading text-[var(--gold-light)]">Governance</p>
            <p className="text-sm text-[var(--text-muted)]">
              Vote on platform decisions with your LDX
            </p>
          </div>
          <div className="ldx-utility-card">
            <p className="text-lg mb-1">🌐</p>
            <p className="font-heading text-[var(--gold-light)]">Ecosystem</p>
            <p className="text-sm text-[var(--text-muted)]">
              Use LDX across VitasMMA, Vitas Health AI, and future Luminara products
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
