import { useEffect, useState } from "react";

import { friendlyError, onboardingApi } from "../../lib/api/onboarding-api";
import { ensureLocalBackend } from "../../lib/ensure-backend";
import { INSTALL_ITEMS } from "./constants";
import { GhostLink, PrimaryButton, SecondaryButton } from "./components/ui";

type ItemState = "pending" | "running" | "done" | "error";

type Props = {
  onComplete: () => void;
};

export function OnboardingInstall({ onComplete }: Props) {
  const [states, setStates] = useState<Record<string, ItemState>>({
    core: "pending",
    ollama: "pending",
    memory: "pending",
    intel: "pending",
  });
  const [error, setError] = useState<string | null>(null);
  const [retrying, setRetrying] = useState(false);

  const runInstall = async () => {
    setError(null);
    setRetrying(true);
    const set = (id: string, s: ItemState) =>
      setStates((prev) => ({ ...prev, [id]: s }));

    try {
      await ensureLocalBackend();
      set("core", "running");
      await onboardingApi.bootstrap(false);
      set("core", "done");

      set("ollama", "running");
      let ollamaOk = false;
      const ping = await window.luminara.ollama.getStatus();
      if (ping.running) {
        ollamaOk = true;
      } else if (!ping.installed) {
        await window.luminara.setup.installOllama();
        await window.luminara.ollama.getStatus();
        ollamaOk = await window.luminara.ollama.getStatus().then((s) => s.running || s.installed);
      } else {
        ollamaOk = true;
      }
      await onboardingApi.installOllama().catch(() => null);
      set("ollama", ollamaOk ? "done" : "error");

      set("memory", "running");
      await delay(600);
      set("memory", "done");

      set("intel", "running");
      await delay(400);
      set("intel", "done");

      onComplete();
    } catch (err) {
      setError(friendlyError(err));
      const failed = Object.entries(states).find(([, v]) => v === "running");
      if (failed) set(failed[0], "error");
    } finally {
      setRetrying(false);
    }
  };

  useEffect(() => {
    void runInstall();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="space-y-6">
      <p className="font-body text-sm text-luminara-muted">
        Setting up Luminara on your computer. This happens automatically — no
        commands or windows to type into.
      </p>
      <ul className="space-y-3">
        {INSTALL_ITEMS.map((item) => {
          const st = states[item.id];
          const icon =
            st === "done" ? "✓" : st === "running" ? "…" : st === "error" ? "×" : "○";
          return (
            <li
              key={item.id}
              className="flex items-center gap-3 rounded-lg border border-luminara-border bg-luminara-surface px-4 py-3"
            >
              <span
                className={`flex h-8 w-8 items-center justify-center rounded-full border font-display text-lg ${
                  st === "done"
                    ? "border-emerald-500/50 text-emerald-400"
                    : st === "error"
                      ? "border-red-500/50 text-red-400"
                      : st === "running"
                        ? "border-luminara-gold text-luminara-gold animate-pulse"
                        : "border-luminara-border text-luminara-muted"
                }`}
              >
                {icon}
              </span>
              <span className="font-body text-sm text-white">{item.label}</span>
            </li>
          );
        })}
      </ul>
      {error && (
        <p className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 font-body text-sm text-red-200">
          {error}
        </p>
      )}
      <div className="flex flex-wrap gap-3">
        {error && (
          <PrimaryButton onClick={() => void runInstall()} disabled={retrying}>
            Retry
          </PrimaryButton>
        )}
        <SecondaryButton
          onClick={() =>
            void window.luminara.system.openExternal(
              "https://luminaradigital.io/help"
            )
          }
        >
          Get help
        </SecondaryButton>
        {!error && states.intel === "done" && (
          <PrimaryButton onClick={onComplete}>Continue</PrimaryButton>
        )}
      </div>
    </div>
  );
}

function delay(ms: number) {
  return new Promise((r) => setTimeout(r, ms));
}
