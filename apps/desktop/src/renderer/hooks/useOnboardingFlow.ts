import { useCallback, useEffect, useMemo, useState } from "react";

import { onboardingApi } from "../lib/api/onboarding-api";
import {
  ONBOARDING_STORAGE_KEY,
  TOTAL_STEPS,
} from "../app/onboarding/constants";
import type {
  BusinessDnaForm,
  OnboardingStep,
  PersistedOnboarding,
} from "../app/onboarding/types";
import { emptyBusinessDna } from "../app/onboarding/types";
import type { SetupState } from "../../shared/types";

function loadPersisted(): PersistedOnboarding {
  try {
    const raw = localStorage.getItem(ONBOARDING_STORAGE_KEY);
    if (!raw) return { currentStep: 1, completedSteps: [] };
    return JSON.parse(raw) as PersistedOnboarding;
  } catch {
    return { currentStep: 1, completedSteps: [] };
  }
}

function savePersisted(data: PersistedOnboarding): void {
  localStorage.setItem(ONBOARDING_STORAGE_KEY, JSON.stringify(data));
}

export function useOnboardingFlow(onComplete: () => void) {
  const [persisted, setPersisted] = useState<PersistedOnboarding>(loadPersisted);
  const [setupState, setSetupState] = useState<SetupState | null>(null);
  const [businessDna, setBusinessDna] = useState<BusinessDnaForm>(emptyBusinessDna);
  const [dnaSubStep, setDnaSubStep] = useState(persisted.dnaSubStep ?? "5a");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const currentStep = persisted.currentStep;
  const completedSteps = useMemo(
    () => new Set(persisted.completedSteps),
    [persisted.completedSteps]
  );

  const persist = useCallback((patch: Partial<PersistedOnboarding>) => {
    setPersisted((prev) => {
      const next = { ...prev, ...patch };
      savePersisted(next);
      return next;
    });
  }, []);

  const refreshSetupState = useCallback(async () => {
    const api = await onboardingApi.getSetupStatus().catch(() => null);
    const ipc = await window.luminara?.setup?.getSetupState?.().catch(() => null);
    if (ipc) {
      setSetupState({
        ...ipc,
        completionPercent: api?.completion_percent ?? ipc.completionPercent,
      });
      return;
    }
    if (api) {
      const checks = api.checks ?? {};
      setSetupState({
        setupComplete: api.completion_percent >= 100,
        completionPercent: api.completion_percent,
        ollamaInstalled: Boolean(checks.ollama),
        modelInstalled: Boolean(checks.model),
        profileCreated: Boolean(checks.profile ?? checks.business_dna),
        connectorsSetup: Boolean(checks.connectors),
      });
    }
  }, []);

  useEffect(() => {
    void refreshSetupState();
  }, [refreshSetupState, currentStep]);

  const completeStep = useCallback(
    async (step: OnboardingStep, patch?: Partial<PersistedOnboarding>) => {
      const done = new Set(persisted.completedSteps);
      done.add(step);
      persist({
        ...patch,
        completedSteps: [...done],
        currentStep: Math.min(step + 1, TOTAL_STEPS) as OnboardingStep,
      });
      await onboardingApi.recordProgress(step);
      setError(null);
    },
    [persist, persisted.completedSteps]
  );

  const goToStep = useCallback(
    (step: OnboardingStep) => {
      if (step < 1 || step > TOTAL_STEPS) return;
      persist({ currentStep: step });
    },
    [persist]
  );

  const goBack = useCallback(() => {
    if (currentStep <= 1) return;
    if (currentStep === 5 && dnaSubStep !== "5a") {
      const order = ["5a", "5b", "5c", "5d"] as const;
      const idx = order.indexOf(dnaSubStep);
      if (idx > 0) {
        setDnaSubStep(order[idx - 1]);
        return;
      }
    }
    goToStep((currentStep - 1) as OnboardingStep);
  }, [currentStep, dnaSubStep, goToStep]);

  const canProceed = useCallback((): boolean => {
    switch (currentStep) {
      case 1:
        return true;
      case 2:
        return true;
      case 3:
        return completedSteps.has(3);
      case 4:
        return completedSteps.has(4) || Boolean(persisted.brainTier);
      case 5:
        if (dnaSubStep === "5a") {
          return (
            businessDna.business_name.trim().length > 1 &&
            /^https?:\/\/.+/i.test(businessDna.website.trim())
          );
        }
        if (dnaSubStep === "5b") {
          return businessDna.core_services[0]?.trim().length > 0;
        }
        return true;
      case 6:
        return true;
      case 7:
        return completedSteps.has(7);
      default:
        return false;
    }
  }, [businessDna, completedSteps, currentStep, dnaSubStep, persisted.brainTier]);

  const finishOnboarding = useCallback(async () => {
    setBusy(true);
    try {
      persist({ finished: true });
      const state = await window.luminara?.setup?.getSetupState?.();
      if (state && !state.setupComplete) {
        await window.luminara?.setup?.runBootstrap?.();
      }
      onComplete();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not finish setup");
    } finally {
      setBusy(false);
    }
  }, [onComplete, persist]);

  const skipBusinessDna = useCallback(async () => {
    await completeStep(5, { dnaSubStep: "5d" });
    goToStep(6);
  }, [completeStep, goToStep]);

  return {
    currentStep,
    completedSteps,
    setupState,
    businessDna,
    setBusinessDna,
    dnaSubStep,
    setDnaSubStep,
    profileId: persisted.profileId,
    setProfileId: (id: string) => persist({ profileId: id }),
    brainTier: persisted.brainTier,
    setBrainTier: (tier: PersistedOnboarding["brainTier"]) =>
      persist({ brainTier: tier }),
    busy,
    setBusy,
    error,
    setError,
    completeStep,
    goToStep,
    goBack,
    canProceed,
    finishOnboarding,
    skipBusinessDna,
    refreshSetupState,
    connectorsSkipped: persisted.connectorsSkipped ?? false,
    setConnectorsSkipped: (v: boolean) => persist({ connectorsSkipped: v }),
  };
}

export type OnboardingFlowState = ReturnType<typeof useOnboardingFlow>;
