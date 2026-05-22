import { useTonConnectUI, useTonWallet } from "@tonconnect/ui-react";
import { useCallback, useMemo } from "react";

export function formatTonAddress(address: string, chars = 4): string {
  if (address.length <= chars * 2 + 3) return address;
  return `${address.slice(0, chars + 2)}…${address.slice(-chars)}`;
}

export function useTonWalletActions() {
  const [tonConnectUI] = useTonConnectUI();
  const wallet = useTonWallet();

  const address = wallet?.account?.address ?? null;
  const connected = Boolean(address);

  const connect = useCallback(async () => {
    await tonConnectUI.openModal();
  }, [tonConnectUI]);

  const disconnect = useCallback(async () => {
    await tonConnectUI.disconnect();
  }, [tonConnectUI]);

  const sendTransaction = useCallback(
    async (messages: {
      address: string;
      amount: string;
      payload?: string;
    }[]) => {
      return tonConnectUI.sendTransaction({
        validUntil: Math.floor(Date.now() / 1000) + 600,
        messages,
      });
    },
    [tonConnectUI]
  );

  const formattedAddress = useMemo(
    () => (address ? formatTonAddress(address) : null),
    [address]
  );

  return {
    address,
    formattedAddress,
    connected,
    connect,
    disconnect,
    sendTransaction,
    tonConnectUI,
  };
}
