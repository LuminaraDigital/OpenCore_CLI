import { useCallback, useEffect, useState } from "react";

import {
  fetchPortalLedger,
  fetchPortalLumaBalance,
  fetchPortalQuests,
  fetchPortalRewards,
  redeemReward,
} from "../../lib/api/client-portal-api";
import { apiRequest } from "../../lib/api/client";

type Props = { profileId: string };

export function ClientCredits({ profileId }: Props) {
  const [balance, setBalance] = useState(0);
  const [tier, setTier] = useState("bronze");
  const [nextThreshold, setNextThreshold] = useState(500);
  const [creditsToNext, setCreditsToNext] = useState(500);
  const [quests, setQuests] = useState<
    Array<{
      key: string;
      title: string;
      description: string;
      target: number;
      reward: number;
      progress: number;
      status: string;
    }>
  >([]);
  const [rewards, setRewards] = useState<
    Array<{
      key: string;
      name: string;
      description: string;
      cost: number;
      icon: string;
      unlocked: boolean;
      credits_needed: number;
    }>
  >([]);
  const [ledger, setLedger] = useState<
    Array<{
      id: string;
      action: string;
      credits_delta: number;
      balance_after: number;
      created_at: string;
    }>
  >([]);
  const [ledgerFilter, setLedgerFilter] = useState("all");
  const [earnCols, setEarnCols] = useState<{ quick: unknown[]; weekly: unknown[]; big: unknown[] }>({
    quick: [],
    weekly: [],
    big: [],
  });

  const load = useCallback(async () => {
    const [bal, q, r, l] = await Promise.all([
      fetchPortalLumaBalance(profileId),
      fetchPortalQuests(profileId),
      fetchPortalRewards(profileId),
      fetchPortalLedger(profileId, ledgerFilter === "all" ? undefined : ledgerFilter),
    ]);
    setBalance(bal.balance);
    setTier(bal.tier);
    setNextThreshold(bal.next_threshold ?? 5000);
    setCreditsToNext(bal.credits_to_next ?? 0);
    setQuests(q.quests);
    setRewards(r.rewards);
    setLedger(l.entries);
    try {
      const opp = await apiRequest<{ quick: unknown[]; weekly: unknown[]; big: unknown[] }>(
        "/client-portal/luma/earning-opportunities"
      );
      setEarnCols(opp);
    } catch {
      setEarnCols({ quick: [], weekly: [], big: [] });
    }
  }, [profileId, ledgerFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const pct = nextThreshold > 0 ? Math.min(100, (balance / nextThreshold) * 100) : 100;
  const arcLen = 2 * Math.PI * 70;
  const filled = (pct / 100) * arcLen;

  const onRedeem = async (key: string) => {
    await redeemReward(key);
    await load();
  };

  return (
    <div className="space-y-10">
      <section className="flex flex-wrap items-center gap-8">
        <svg className="client-portal-luma-arc" viewBox="0 0 160 160">
          <circle cx="80" cy="80" r="70" fill="none" stroke="var(--cp-border)" strokeWidth="10" />
          <circle
            cx="80"
            cy="80"
            r="70"
            fill="none"
            stroke="var(--cp-gold)"
            strokeWidth="10"
            strokeDasharray={`${filled} ${arcLen}`}
            strokeLinecap="round"
            transform="rotate(-90 80 80)"
          />
          <text x="80" y="75" textAnchor="middle" className="fill-[var(--cp-gold-soft)] text-3xl font-bold">
            {balance.toLocaleString()}
          </text>
          <text x="80" y="98" textAnchor="middle" className="fill-[var(--cp-text-muted)] text-xs">
            LUMA
          </text>
        </svg>
        <div>
          <span className="rounded-full border border-[var(--cp-gold)] px-3 py-1 text-sm capitalize text-[var(--cp-gold-soft)]">
            {tier} tier
          </span>
          <p className="mt-3 text-sm text-[var(--cp-text-muted)]">
            Next reward unlocks at {nextThreshold.toLocaleString()} credits
          </p>
          <div className="mt-2 h-2 w-64 max-w-full rounded-full bg-[var(--cp-border)]">
            <div
              className="h-full rounded-full bg-[var(--cp-gold)]"
              style={{ width: `${pct}%` }}
            />
          </div>
          <p className="text-xs text-[var(--cp-text-muted)] mt-1">
            {creditsToNext.toLocaleString()} credits to go
          </p>
        </div>
      </section>

      <section>
        <h2 className="font-heading text-lg mb-4">Earn more LUMA</h2>
        <div className="grid gap-4 md:grid-cols-3">
          {(["quick", "weekly", "big"] as const).map((col) => (
            <div key={col} className="rounded-xl border border-[var(--cp-border)] p-4">
              <h3 className="text-sm uppercase text-[var(--cp-text-muted)] mb-3">
                {col === "quick" ? "Quick (5–30 min)" : col === "weekly" ? "This Week" : "Big Wins"}
              </h3>
              <ul className="space-y-2 text-sm">
                {(earnCols[col] as Array<{ title: string; reward: number; description?: string }>).map(
                  (item) => (
                    <li key={item.title}>
                      <strong>{item.title}</strong>
                      <br />
                      <span className="text-[var(--cp-gold-soft)]">+{item.reward} LUMA</span>
                    </li>
                  )
                )}
              </ul>
            </div>
          ))}
        </div>
      </section>

      <section>
        <h2 className="font-heading text-lg mb-4">Quests</h2>
        <div className="space-y-3">
          {quests.map((q) => (
            <div
              key={q.key}
              className={`rounded-xl border p-4 ${
                q.status === "completed"
                  ? "border-[var(--cp-success)]/40 opacity-80"
                  : "border-[var(--cp-border)]"
              }`}
            >
              <div className="flex justify-between gap-2">
                <div>
                  <p className="font-medium">
                    {q.status === "completed" && "✓ "}
                    {q.title}
                  </p>
                  <p className="text-xs text-[var(--cp-text-muted)]">{q.description}</p>
                </div>
                <span className="text-[var(--cp-gold-soft)] text-sm">+{q.reward}</span>
              </div>
              <div className="mt-2 h-1.5 rounded-full bg-[var(--cp-border)]">
                <div
                  className="h-full rounded-full bg-[var(--cp-gold)]"
                  style={{ width: `${(q.progress / q.target) * 100}%` }}
                />
              </div>
              {q.status !== "completed" && (
                <button type="button" className="client-portal-btn-ghost text-xs mt-2">
                  Continue
                </button>
              )}
            </div>
          ))}
        </div>
      </section>

      <section>
        <h2 className="font-heading text-lg mb-4">Redemption centre</h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {rewards.map((r) => (
            <div
              key={r.key}
              className={`rounded-xl border p-4 ${
                r.unlocked ? "border-[var(--cp-gold)]" : "border-[var(--cp-border)] opacity-60"
              }`}
            >
              <p className="text-2xl">{r.icon}</p>
              <p className="font-medium mt-2">{r.name}</p>
              <p className="text-xs text-[var(--cp-text-muted)]">{r.description}</p>
              <p className="mt-2 text-[var(--cp-gold-soft)]">{r.cost} LUMA</p>
              {r.unlocked ? (
                <button
                  type="button"
                  className="client-portal-btn-gold text-sm mt-3 w-full"
                  onClick={() => void onRedeem(r.key)}
                >
                  Redeem
                </button>
              ) : (
                <p className="text-xs mt-2">Need {r.credits_needed} more</p>
              )}
            </div>
          ))}
        </div>
      </section>

      <section>
        <h2 className="font-heading text-lg mb-2">LUMA history</h2>
        <div className="client-portal-tabs mb-3">
          {["all", "earned", "spent", "quest"].map((f) => (
            <button
              key={f}
              type="button"
              className={`client-portal-tab ${ledgerFilter === f ? "client-portal-tab--active" : ""}`}
              onClick={() => setLedgerFilter(f)}
            >
              {f}
            </button>
          ))}
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-[var(--cp-text-muted)] border-b border-[var(--cp-border)]">
              <th className="py-2">Date</th>
              <th>Action</th>
              <th>LUMA</th>
              <th>Balance</th>
            </tr>
          </thead>
          <tbody>
            {ledger.map((row) => (
              <tr key={row.id} className="border-b border-[var(--cp-border)]/50">
                <td className="py-2">{new Date(row.created_at).toLocaleDateString()}</td>
                <td>{row.action}</td>
                <td className={row.credits_delta >= 0 ? "text-[var(--cp-success)]" : "text-red-300"}>
                  {row.credits_delta >= 0 ? "+" : ""}
                  {row.credits_delta}
                </td>
                <td>{row.balance_after}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
