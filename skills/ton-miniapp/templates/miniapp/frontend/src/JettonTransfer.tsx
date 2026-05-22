import { useState } from "react";
import { useTonWalletActions } from "./hooks/useTonWallet";

const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

type JettonTransferProps = {
  /** Jetton master contract address */
  jettonMaster: string;
  /** Recipient TON address */
  destination: string;
  /** Human amount (e.g. 1.5) — backend converts with decimals */
  defaultAmount?: string;
};

/**
 * Request Jetton transfer payload from backend, then sign via TON Connect.
 */
export function JettonTransfer({
  jettonMaster,
  destination,
  defaultAmount = "1",
}: JettonTransferProps) {
  const { connected, address, sendTransaction } = useTonWalletActions();
  const [amount, setAmount] = useState(defaultAmount);
  const [status, setStatus] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSend = async () => {
    if (!connected || !address) {
      setStatus("Connect wallet first");
      return;
    }
    setLoading(true);
    setStatus(null);
    try {
      const res = await fetch(`${API_URL}/ton/jetton-transfer-payload`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          owner_address: address,
          jetton_master: jettonMaster,
          destination,
          amount,
        }),
      });
      if (!res.ok) throw new Error(await res.text());
      const data = (await res.json()) as {
        messages: { address: string; amount: string; payload?: string }[];
      };
      const result = await sendTransaction(data.messages);
      setStatus(`Sent: ${result.boc.slice(0, 16)}…`);
    } catch (e) {
      setStatus(e instanceof Error ? e.message : "Transfer failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="card">
      <h2>Send Jetton</h2>
      <label>
        Amount
        <input
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
          inputMode="decimal"
          style={{ display: "block", width: "100%", marginTop: 4 }}
        />
      </label>
      <button type="button" disabled={!connected || loading} onClick={() => void handleSend()}>
        {loading ? "Signing…" : "Send Jetton"}
      </button>
      {status && <p className="muted">{status}</p>}
    </section>
  );
}
