import { useEffect, useState } from "react";

import { obsidianStatus, syncObsidian } from "../../lib/api/kanban-api";

type Props = { board?: string };

export function ObsidianSyncIndicator({ board }: Props) {
  const [status, setStatus] = useState<{ running: boolean; kanban_path?: string } | null>(
    null
  );
  const [syncing, setSyncing] = useState(false);
  const [lastSync, setLastSync] = useState<number | null>(null);

  useEffect(() => {
    const load = () => void obsidianStatus().then(setStatus);
    load();
    const id = setInterval(load, 30000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    if (!status?.running) return;
    const id = setInterval(() => {
      setSyncing(true);
      void syncObsidian(board)
        .then(() => setLastSync(Date.now()))
        .finally(() => setSyncing(false));
    }, 30 * 60 * 1000);
    return () => clearInterval(id);
  }, [status?.running, board]);

  const label = syncing
    ? "Syncing…"
    : status?.running
      ? lastSync
        ? `Synced ${Math.floor((Date.now() - lastSync) / 60000)}m ago`
        : "Connected"
      : "Not connected";

  return (
    <button
      type="button"
      title={status?.kanban_path}
      className="flex items-center gap-1 rounded border border-[#2a2a2a] px-2 py-1 text-[10px] text-[#c9a84c]"
      onClick={() => {
        setSyncing(true);
        void syncObsidian(board)
          .then(() => setLastSync(Date.now()))
          .finally(() => setSyncing(false));
      }}
    >
      ◆ {label}
    </button>
  );
}
