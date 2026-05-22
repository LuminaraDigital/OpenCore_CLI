import { TonConnectButton } from "@tonconnect/ui-react";
import { useTonWalletActions } from "./hooks/useTonWallet";

/**
 * Wallet connection UI: connect, address display, disconnect.
 * TonConnectButton handles the connect modal; we add explicit disconnect.
 */
export function TonConnectPanel() {
  const { formattedAddress, connected, disconnect } = useTonWalletActions();

  return (
    <section className="card">
      <h2>Wallet</h2>
      <TonConnectButton />
      {connected && formattedAddress && (
        <>
          <p className="muted">Connected: {formattedAddress}</p>
          <button type="button" onClick={() => void disconnect()}>
            Disconnect
          </button>
        </>
      )}
    </section>
  );
}
