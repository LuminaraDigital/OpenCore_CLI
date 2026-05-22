import { useEffect, useState } from "react";

import type { SystemSpecs } from "../../../shared/types";
import { CheckRow, PrimaryButton } from "./components/ui";

type Check = {
  id: string;
  label: string;
  detail: string;
  status: "pending" | "running" | "ok" | "warn" | "fail";
};

type Props = { onContinue: () => void };

export function OnboardingSystemCheck({ onContinue }: Props) {
  const [checks, setChecks] = useState<Check[]>([]);
  const [running, setRunning] = useState(true);

  useEffect(() => {
    let cancelled = false;

    async function run() {
      const rows: Check[] = [];
      let specs: SystemSpecs | null = null;
      try {
        specs = await window.luminara.system.getSpecs();
      } catch {
        specs = null;
      }

      const osOk = !specs || specs.isWindows10Plus || specs.platform !== "win32";
      rows.push({
        id: "os",
        label: "Windows version",
        detail: specs
          ? osOk
            ? "You're on a supported version of Windows."
            : "We recommend Windows 10 or newer for the best experience."
          : "Could not verify — you can still continue.",
        status: osOk ? "ok" : "warn",
      });

      const ram = specs?.ramGb ?? 8;
      rows.push({
        id: "ram",
        label: "Memory (RAM)",
        detail:
          ram >= 16
            ? `You have ${ram}GB RAM — great for the Best Quality brain.`
            : ram >= 8
              ? `You have ${ram}GB RAM — enough for Fast or Balanced.`
              : `${ram}GB detected — we recommend 8GB or more.`,
        status: ram >= 8 ? "ok" : "warn",
      });

      const disk = specs?.freeDiskGb;
      rows.push({
        id: "disk",
        label: "Free disk space",
        detail:
          disk == null
            ? "We'll use about 20GB for your private AI — keep some space free."
            : disk >= 20
              ? `${disk}GB free on your main drive — plenty of room.`
              : `${disk}GB free — we recommend 20GB+ for the AI download.`,
        status: disk == null || disk >= 10 ? "ok" : "warn",
      });

      let online = false;
      try {
        const res = await fetch("http://127.0.0.1:8742/health", {
          signal: AbortSignal.timeout(3000),
        });
        online = res.ok;
      } catch {
        online = navigator.onLine;
      }
      rows.push({
        id: "net",
        label: "Internet connection",
        detail: online
          ? "You're online — needed for one-time downloads and optional connections."
          : "We couldn't verify internet — downloads may fail until you're connected.",
        status: online ? "ok" : "warn",
      });

      const inference = await window.luminara.inference.detect();

      if (inference.name === "atomic-chat") {
        rows.push({
          id: "atomic",
          label: "Atomic Chat",
          detail: inference.hasLuminaraBrain
            ? "Atomic Chat with Luminara Brain — no download needed."
            : "Atomic Chat detected — we'll add the Luminara Brain model.",
          status: "ok",
        });
      } else {
        rows.push({
          id: "atomic",
          label: "Atomic Chat",
          detail: "Not found — we'll set up Ollama instead.",
          status: "ok",
        });
      }

      const ollama = await window.luminara.ollama.getStatus();
      rows.push({
        id: "ollama",
        label: "Ollama",
        detail:
          inference.name === "ollama" && inference.hasLuminaraBrain
            ? "Ollama with Luminara Brain — ready to go."
            : ollama.installed
              ? ollama.running
                ? "Ollama installed and running."
                : "Ollama installed — we'll start it for you."
              : "Not found — we'll install it automatically.",
        status: ollama.installed || inference.name === "ollama" ? "ok" : "ok",
      });

      if (!cancelled) {
        setChecks(rows);
        setRunning(false);
      }
    }

    void run();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="space-y-6">
      <p className="font-body text-sm text-luminara-muted">
        We&apos;re making sure your computer is ready. A yellow warning is
        fine — you can still continue.
      </p>
      <ul className="space-y-3">
        {checks.map((c) => (
          <CheckRow
            key={c.id}
            status={c.status}
            label={c.label}
            detail={c.detail}
          />
        ))}
        {running && (
          <p className="font-body text-sm text-luminara-gold animate-pulse">
            Running checks…
          </p>
        )}
      </ul>
      <PrimaryButton
        onClick={onContinue}
        disabled={running}
        className="w-full sm:w-auto"
      >
        Continue
      </PrimaryButton>
    </div>
  );
}
