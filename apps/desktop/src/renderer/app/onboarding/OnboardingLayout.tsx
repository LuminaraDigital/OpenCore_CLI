import type { ReactNode } from "react";

import { Logo } from "../../components/branding/Logo";
import { STEP_TITLES, TOTAL_STEPS } from "./constants";
import type { OnboardingStep } from "./types";

type Props = {
  step: OnboardingStep;
  children: ReactNode;
  onBack?: () => void;
  footer?: ReactNode;
};

export function OnboardingLayout({ step, children, onBack, footer }: Props) {
  const progress = (step / TOTAL_STEPS) * 100;

  return (
    <div className="relative flex min-h-screen flex-col bg-luminara-bg font-body text-white">
      <header className="relative z-10 flex items-center justify-between border-b border-luminara-border/50 px-6 py-4">
        <div className="flex items-center gap-3">
          <Logo variant="mark" className="h-10 w-10" alt="Luminara" />
          <span className="font-display text-xl tracking-wide text-luminara-gold">
            Luminara
          </span>
        </div>
        <button
          type="button"
          onClick={() =>
            void window.luminara.system.openExternal(
              "https://luminaradigital.io/help"
            )
          }
          className="rounded-md border border-luminara-border px-3 py-1.5 font-body text-xs text-luminara-muted transition hover:border-luminara-gold/40 hover:text-luminara-gold"
        >
          Help
        </button>
      </header>

      <div className="relative z-10 px-6 pt-4">
        <p className="font-body text-xs uppercase tracking-widest text-luminara-muted">
          Step {step} of {TOTAL_STEPS}
        </p>
        <div className="mt-2 h-1 w-full overflow-hidden rounded-full bg-luminara-border/30">
          <div
            className="h-full bg-luminara-gold transition-all duration-700 ease-out"
            style={{ width: `${progress}%` }}
          />
        </div>
        <h1 className="mt-4 font-display text-3xl font-semibold tracking-tight text-white md:text-4xl">
          {STEP_TITLES[step]}
        </h1>
      </div>

      <main className="relative z-10 mx-auto w-full max-w-2xl flex-1 px-6 py-8">
        {children}
      </main>

      <footer className="relative z-10 flex items-center justify-between border-t border-luminara-border/50 px-6 py-4">
        <button
          type="button"
          disabled={step <= 1 || !onBack}
          onClick={onBack}
          className="rounded-lg px-4 py-2 font-body text-sm text-luminara-muted transition hover:text-white disabled:invisible"
        >
          ← Back
        </button>
        <div className="flex gap-3">{footer}</div>
      </footer>
    </div>
  );
}
