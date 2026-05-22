import { useEffect, useState } from "react";

import type { InferenceBackendInfo } from "../../../shared/types";
import { Logo } from "../../components/branding/Logo";
import { GoldParticles } from "./components/GoldParticles";
import { GhostLink, PrimaryButton } from "./components/ui";

type Props = { onBegin: () => void };

export function OnboardingWelcome({ onBegin }: Props) {
  const [showDetails, setShowDetails] = useState(false);
  const [, setInference] = useState<InferenceBackendInfo | null>(null);

  useEffect(() => {
    void window.luminara?.inference?.detect?.().then(setInference);
  }, []);

  return (
    <div className="relative flex min-h-[70vh] flex-col items-center justify-center text-center">
      <GoldParticles />
      <div className="relative z-10 max-w-lg animate-fade-in">
        <Logo variant="full" className="mx-auto mb-6 h-16 w-16" alt="Luminara" />
        <h2 className="font-display text-4xl font-semibold leading-tight text-white md:text-5xl">
          Your AI Marketing Team Starts Here
        </h2>
        <p className="mt-4 font-body text-base leading-relaxed text-luminara-muted">
          Luminara watches your marketing, finds the right clients, and drafts
          the work. Let&apos;s get you set up — it takes about 5 minutes.
        </p>
        <div className="mt-8 flex flex-col items-center gap-3">
          <PrimaryButton onClick={onBegin} className="min-w-[200px]">
            Begin setup
          </PrimaryButton>
          <GhostLink onClick={() => setShowDetails((v) => !v)}>
            What will be installed?
          </GhostLink>
        </div>
        {showDetails && (
          <ul className="mt-6 space-y-2 rounded-xl border border-luminara-border bg-luminara-surface/90 p-4 text-left font-body text-sm text-luminara-muted animate-slide-up">
            <li>• Your private AI model (runs only on this computer)</li>
            <li>• Luminara Brain — your marketing intelligence</li>
            <li>• Tools to research leads, draft outreach, and read your data</li>
          </ul>
        )}
      </div>
    </div>
  );
}
