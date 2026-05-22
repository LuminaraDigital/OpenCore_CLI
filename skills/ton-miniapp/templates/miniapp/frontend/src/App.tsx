import { useEffect } from "react";
import WebApp from "@twa-dev/sdk";
import { TonConnectUIProvider } from "@tonconnect/ui-react";
import { TonConnectPanel } from "./TonConnect";
import { JettonTransfer } from "./JettonTransfer";
import { TonPay } from "./TonPay";

const manifestUrl =
  import.meta.env.VITE_TON_MANIFEST_URL ??
  `${window.location.origin}/tonconnect-manifest.json`;

// Example testnet Jetton master — replace with your token
const JETTON_MASTER = "EQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAM9c";
const DEMO_RECIPIENT = "EQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAM9c";

export default function App() {
  useEffect(() => {
    WebApp.ready();
    WebApp.expand();
    WebApp.setHeaderColor("secondary_bg_color");
  }, []);

  return (
    <TonConnectUIProvider manifestUrl={manifestUrl}>
      <main className="card">
        <h1>TON Mini App</h1>
        <p className="muted">Telegram WebApp + TON Connect</p>
        <TonConnectPanel />
        <JettonTransfer
          jettonMaster={JETTON_MASTER}
          destination={DEMO_RECIPIENT}
          defaultAmount="0.1"
        />
        <TonPay amountTon="0.05" />
      </main>
    </TonConnectUIProvider>
  );
}
