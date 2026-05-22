import { useCallback, useEffect, useState } from "react";

import { AgentChatPanel } from "../../components/layout/AgentChatPanel";
import { LuminaraCopilotProvider } from "../../components/copilotkit/LuminaraCopilotProvider";
import {
  DEMO_BUSINESS_NAME,
  DEMO_PROFILE_ID,
} from "./client-portal-demo";
import {
  fetchPortalHome,
  isPortalDemoMode,
} from "../../lib/api/client-portal-api";
import { ClientCredits } from "./ClientCredits";
import { ClientHome } from "./ClientHome";
import { ClientLeads } from "./ClientLeads";
import { ClientLogin } from "./ClientLogin";
import { ClientPortalLayout, type PortalView } from "./ClientPortalLayout";
import { ClientSettings } from "./ClientSettings";
import { ClientThisWeek } from "./ClientThisWeek";
import "./client-portal.css";

type Props = {
  demo?: boolean;
  onExitInternal?: () => void;
};

export function ClientPortalApp({ demo: demoProp, onExitInternal }: Props) {
  const demo = demoProp ?? isPortalDemoMode();
  const [authenticated, setAuthenticated] = useState(demo);
  const [view, setView] = useState<PortalView>("home");
  const [profileId, setProfileId] = useState(DEMO_PROFILE_ID);
  const [businessName, setBusinessName] = useState(DEMO_BUSINESS_NAME);
  const [lumaBalance, setLumaBalance] = useState(1840);
  const [chatOpen, setChatOpen] = useState(false);

  const refreshSession = useCallback(async () => {
    if (demo) {
      setProfileId(DEMO_PROFILE_ID);
      setBusinessName(DEMO_BUSINESS_NAME);
      const home = await fetchPortalHome(DEMO_PROFILE_ID);
      setLumaBalance(home.luma_balance);
      return;
    }
    const session = await window.luminara.auth.getSession();
    if (!session) {
      setAuthenticated(false);
      return;
    }
    setProfileId(session.profileId);
    setBusinessName(session.businessName);
    const home = await fetchPortalHome(session.profileId);
    setLumaBalance(home.luma_balance);
  }, [demo]);

  useEffect(() => {
    void (async () => {
      if (demo) {
        localStorage.setItem("luminara_portal_demo", "1");
        try {
          await fetch("http://127.0.0.1:8742/client-portal/seed-demo", { method: "POST" });
        } catch {
          /* offline demo uses mocks */
        }
        setAuthenticated(true);
        await refreshSession();
        return;
      }
      const loggedIn = await window.luminara.auth.isLoggedIn();
      setAuthenticated(loggedIn);
      if (loggedIn) await refreshSession();
    })();
  }, [demo, refreshSession]);

  const enterDemo = () => {
    localStorage.setItem("luminara_portal_demo", "1");
    window.location.search = "?portal=demo";
    setAuthenticated(true);
    void refreshSession();
  };

  const logout = async () => {
    await window.luminara.auth.logout();
    localStorage.removeItem("luminara_portal_demo");
    setAuthenticated(false);
  };

  if (!authenticated) {
    return (
      <ClientLogin
        onSuccess={() => {
          setAuthenticated(true);
          void refreshSession();
        }}
        onDemo={enterDemo}
      />
    );
  }

  return (
    <LuminaraCopilotProvider>
      <ClientPortalLayout
        businessName={businessName}
        lumaBalance={lumaBalance}
        view={view}
        onNavigate={setView}
        onLogout={demo ? undefined : () => void logout()}
      >
        {view === "home" && (
          <ClientHome
            profileId={profileId}
            onNavigateApprovals={() => setView("settings")}
            onAskLuminara={() => setChatOpen(true)}
          />
        )}
        {view === "this-week" && (
          <ClientThisWeek
            profileId={profileId}
            onAsk={(p) => {
              setChatOpen(true);
              window.dispatchEvent(new CustomEvent("luminara:copilot-prefill", { detail: p }));
            }}
          />
        )}
        {view === "leads" && <ClientLeads profileId={profileId} />}
        {view === "credits" && <ClientCredits profileId={profileId} />}
        {view === "settings" && (
          <ClientSettings profileId={profileId} businessName={businessName} />
        )}
        {onExitInternal && (
          <button
            type="button"
            className="fixed bottom-4 left-4 z-50 client-portal-btn-ghost text-xs"
            onClick={onExitInternal}
          >
            ← Internal dashboard
          </button>
        )}
      </ClientPortalLayout>
      {chatOpen && (
        <div className="fixed inset-y-0 right-0 z-40 w-[var(--right-panel-width)] shadow-2xl">
          <AgentChatPanel />
        </div>
      )}
    </LuminaraCopilotProvider>
  );
}
