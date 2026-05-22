import { useEffect, useState } from "react";

import { LDXBridgePanel } from "../../components/bridge/LDXBridgePanel";
import { MigrationConsole } from "../../components/bridge/MigrationConsole";
import { BrainUpgradePanel } from "./BrainUpgradePanel";
import { ClawMonitor } from "./ClawMonitor";
import { ApiKeysPanel } from "./ApiKeysPanel";
import { GoogleAccountSetup } from "./GoogleAccountSetup";
import { DiagnosticsPanel } from "./DiagnosticsPanel";
import { GhostBuildPanel } from "./GhostBuildPanel";
import { OllamaRemotePanel } from "./OllamaRemotePanel";

type Props = {
  profileId: string;
  onOpenClientPortal?: () => void;
  /** Show internal LDX migration console (Luminara Digital team). */
  showAdminBridge?: boolean;
};

export function Settings({ profileId, onOpenClientPortal, showAdminBridge }: Props) {
  const [backend, setBackend] = useState<string>("checking…");
  const [launchAtLogin, setLaunchAtLogin] = useState(false);

  useEffect(() => {
    void window.luminara.backend.getStatus().then((s) => {
      setBackend(s.healthy ? `Connected · ${s.url}` : "Offline");
    });
    void window.luminara.startup.isRegistered().then(setLaunchAtLogin);
  }, []);

  return (
    <div className="mx-auto max-w-3xl overflow-y-auto p-8">
      <h1 className="font-heading text-3xl text-[var(--gold)]">Settings</h1>
      <div className="luminara-card mt-6 space-y-4 p-6">
        <div>
          <p className="text-xs uppercase text-[var(--text-muted)]">Active profile</p>
          <p className="font-body text-[var(--text-primary)]">{profileId}</p>
        </div>
        <div>
          <p className="text-xs uppercase text-[var(--text-muted)]">Local API</p>
          <p className="font-body text-[var(--text-secondary)]">{backend}</p>
        </div>
        <label className="flex cursor-pointer items-center gap-3 font-body text-sm text-[var(--text-secondary)]">
          <input
            type="checkbox"
            checked={launchAtLogin}
            onChange={(e) => {
              const on = e.target.checked;
              setLaunchAtLogin(on);
              void (on
                ? window.luminara.startup.enable()
                : window.luminara.startup.disable());
            }}
            className="h-4 w-4 accent-[var(--gold)]"
          />
          Launch Luminara when computer starts
        </label>
        {onOpenClientPortal && (
          <button type="button" className="btn-gold w-full" onClick={onOpenClientPortal}>
            Open client portal
          </button>
        )}
        <button
          type="button"
          className="btn-ghost"
          onClick={() => void window.luminara.logs.openLogsFolder()}
        >
          Open logs folder
        </button>
        <button
          type="button"
          className="btn-gold"
          onClick={() => void window.luminara.backend.restart()}
        >
          Restart backend
        </button>
      </div>
      <GoogleAccountSetup />
      <OllamaRemotePanel />
      <GhostBuildPanel />
      <ApiKeysPanel />
      <LDXBridgePanel profileId={profileId} />
      {showAdminBridge && <MigrationConsole />}
      <BrainUpgradePanel />
      <ClawMonitor />
      <div className="mt-10">
        <DiagnosticsPanel profileId={profileId} />
      </div>
    </div>
  );
}
