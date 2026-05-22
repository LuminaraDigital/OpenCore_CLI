import { useOnboardingFlow } from "../../hooks/useOnboardingFlow";
import { OnboardingLayout } from "./OnboardingLayout";
import { OnboardingWelcome } from "./OnboardingWelcome";
import { OnboardingSystemCheck } from "./OnboardingSystemCheck";
import { OnboardingInstall } from "./OnboardingInstall";
import { OnboardingModelChoice } from "./OnboardingModelChoice";
import { OnboardingBusinessDNA } from "./OnboardingBusinessDNA";
import { OnboardingConnectors } from "./OnboardingConnectors";
import { OnboardingFirstWin } from "./OnboardingFirstWin";
import { PrimaryButton } from "./components/ui";
import type { OnboardingStep } from "./types";

type Props = { onComplete: () => void };

export function OnboardingFlow({ onComplete }: Props) {
  const flow = useOnboardingFlow(onComplete);
  const step = flow.currentStep;

  const footer =
    step === 1 ? null : step === 3 || step === 4 || step === 5 || step === 7 ? null : (
      <PrimaryButton
        disabled={!flow.canProceed() || flow.busy}
        onClick={() => {
          if (step === 2) void flow.completeStep(2).then(() => flow.goToStep(3));
          if (step === 6) void flow.completeStep(6).then(() => flow.goToStep(7));
        }}
      >
        Continue
      </PrimaryButton>
    );

  let body: React.ReactNode = null;

  switch (step as OnboardingStep) {
    case 1:
      body = (
        <OnboardingWelcome
          onBegin={() => void flow.completeStep(1).then(() => flow.goToStep(2))}
        />
      );
      break;
    case 2:
      body = (
        <OnboardingSystemCheck
          onContinue={() => void flow.completeStep(2).then(() => flow.goToStep(3))}
        />
      );
      break;
    case 3:
      body = (
        <OnboardingInstall
          onComplete={() => void flow.completeStep(3).then(() => flow.goToStep(4))}
        />
      );
      break;
    case 4:
      body = (
        <OnboardingModelChoice
          selected={flow.brainTier}
          onSelect={(t) => flow.setBrainTier(t)}
          onComplete={() =>
            void flow.completeStep(4, { brainTier: flow.brainTier }).then(() =>
              flow.goToStep(5)
            )
          }
        />
      );
      break;
    case 5:
      body = <OnboardingBusinessDNA {...flow} />;
      break;
    case 6:
      body = (
        <OnboardingConnectors
          profileId={flow.profileId}
          onSkip={() => {
            flow.setConnectorsSkipped(true);
            void flow.completeStep(6).then(() => flow.goToStep(7));
          }}
          onContinue={() => void flow.completeStep(6).then(() => flow.goToStep(7))}
        />
      );
      break;
    case 7:
      body = (
        <OnboardingFirstWin
          profileId={flow.profileId}
          website={flow.businessDna.website}
          connectorsConnected={flow.connectorsSkipped ? 0 : 2}
          onOpenDashboard={() =>
            void flow.completeStep(7).then(() => flow.finishOnboarding())
          }
        />
      );
      break;
    default:
      body = null;
  }

  if (step === 1) {
    return <div className="min-h-screen bg-luminara-bg">{body}</div>;
  }

  return (
    <OnboardingLayout
      step={step}
      onBack={flow.goBack}
      footer={footer}
    >
      {flow.error && (
        <p className="mb-4 rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-2 font-body text-sm text-red-200">
          {flow.error}
        </p>
      )}
      {body}
    </OnboardingLayout>
  );
}
