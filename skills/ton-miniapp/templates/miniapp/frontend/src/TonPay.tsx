import { useCallback, useEffect, useState } from "react";
import { useTonWalletActions } from "./hooks/useTonWallet";

const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

/**
 * Create invoice on backend, pay with native TON via TON Connect, poll until paid.
 */
export function TonPay({ amountTon = "0.1" }: { amountTon?: string }) {
  const { connected, sendTransaction } = useTonWalletActions();
  const [invoiceId, setInvoiceId] = useState<string | null>(null);
  const [status, setStatus] = useState("idle");
  const [merchant, setMerchant] = useState("");
  const [comment, setComment] = useState("");

  const createAndPay = useCallback(async () => {
    if (!connected) {
      setStatus("Connect wallet first");
      return;
    }
    setStatus("creating");
    const res = await fetch(`${API_URL}/pay/invoice`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ amount_ton: amountTon }),
    });
    if (!res.ok) throw new Error(await res.text());
    const inv = await res.json();
    setInvoiceId(inv.invoice_id);
    setMerchant(inv.merchant_wallet);
    setComment(inv.comment);
    setStatus("paying");
    await sendTransaction([
      {
        address: inv.merchant_wallet,
        amount: String(inv.amount_nano),
        payload: inv.comment,
      },
    ]);
    setStatus("confirming");
  }, [amountTon, connected, sendTransaction]);

  useEffect(() => {
    if (!invoiceId || status !== "confirming") return;
    const id = setInterval(async () => {
      const r = await fetch(`${API_URL}/pay/invoice/${invoiceId}`);
      const data = await r.json();
      if (data.status === "paid") {
        setStatus("paid");
        clearInterval(id);
      }
    }, Number(import.meta.env.VITE_PAYMENT_POLL_MS ?? 3000));
    return () => clearInterval(id);
  }, [invoiceId, status]);

  return (
    <section className="card">
      <h2>TON Pay</h2>
      <p className="muted">Amount: {amountTon} TON → {merchant || "merchant"}</p>
      <button type="button" disabled={!connected || status === "confirming"} onClick={() => void createAndPay()}>
        Pay with TON
      </button>
      {comment && <p className="muted">Memo: {comment}</p>}
      <p className="muted">Status: {status}</p>
    </section>
  );
}
