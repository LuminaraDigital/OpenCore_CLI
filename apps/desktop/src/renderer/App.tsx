import { useCallback, useEffect, useState } from "react";

import { AppShell } from "./components/layout/AppShell";
import { ClientPortalApp } from "./app/client-portal/ClientPortalApp";
import { OnboardingFlow } from "./app/onboarding/OnboardingFlow";
import { ONBOARDING_STORAGE_KEY } from "./app/onboarding/constants";
import { isPortalDemoMode } from "./lib/api/client-portal-api";

function isClientPortalActive(): boolean {
  const params = new URLSearchParams(window.location.search);
  if (params.get("main") === "1") return false;
  if (params.get("portal") === "demo" || params.get("portal") === "1") return true;
  if (localStorage.getItem("luminara_portal_demo") === "1") return true;
  if (localStorage.getItem("luminara_client_portal") === "1") return true;
  return false;
}

export function App() {
  const [portalActive] = useState(() => isClientPortalActive());
  const [showOnboarding, setShowOnboarding] = useState<boolean | null>(null);

  const resolveGate = useCallback(async () => {
    if (portalActive) {
      setShowOnboarding(false);
      return;
    }
    const params = new URLSearchParams(window.location.search);
    if (params.get("main") === "1") {
      setShowOnboarding(false);
      return;
    }
    try {
      const raw = localStorage.getItem(ONBOARDING_STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw) as { finished?: boolean; setupComplete?: boolean };
        if (parsed.finished || parsed.setupComplete) {
          setShowOnboarding(false);
          return;
        }
      }
      const setup = await Promise.race([
        window.luminara?.setup?.getSetupState?.() ??
          Promise.reject(new Error("Preload bridge missing")),
        new Promise<never>((_, reject) =>
          setTimeout(() => reject(new Error("Setup check timed out")), 8000)
        ),
      ]);
      setShowOnboarding(!setup.setupComplete);
    } catch {
      setShowOnboarding(true);
    }
  }, [portalActive]);

  useEffect(() => {
    void resolveGate();
  }, [resolveGate]);

  if (portalActive) {
    return (
      <ClientPortalApp
        demo={isPortalDemoMode()}
        onExitInternal={() => {
          localStorage.removeItem("luminara_portal_demo");
          localStorage.removeItem("luminara_client_portal");
          window.location.href = window.location.pathname;
        }}
      />
    );
  }

  if (showOnboarding === null) {
    return (
      <div
        className="flex min-h-screen items-center justify-center bg-luminara-bg"
        style={{
          minHeight: "100vh",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          background: "#0d0d0d",
          color: "#c9a84c",
          fontFamily: "'DM Sans', system-ui, sans-serif",
        }}
      >
        <p className="font-body text-luminara-gold animate-pulse">Loading Luminara…</p>
      </div>
    );
  }

  if (showOnboarding) {
    return (
      <OnboardingFlow
        onComplete={() => {
          localStorage.setItem(
            ONBOARDING_STORAGE_KEY,
            JSON.stringify({ finished: true, setupComplete: true })
          );
          setShowOnboarding(false);
        }}
      />
    );
  }

  return (
    <AppShell
      onOpenClientPortal={() => {
        localStorage.setItem("luminara_client_portal", "1");
        window.location.reload();
      }}
    />
  );
}
