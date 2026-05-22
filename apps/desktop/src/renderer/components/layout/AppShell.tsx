import { useCallback, useEffect, useState } from "react";

import { ApprovalInbox } from "../../app/approvals/ApprovalInbox";
import { Connectors } from "../../app/connectors/Connectors";
import { KanbanPage } from "../../app/kanban/KanbanPage";
import { ExchangeDashboard } from "../exchange/ExchangeDashboard";
import { ProvenanceViewer } from "../provenance/ProvenanceViewer";
import { QADashboard } from "../qa/QADashboard";
import { Leads } from "../../app/leads/Leads";
import { Reports } from "../../app/reports/Reports";
import { Settings } from "../../app/settings/Settings";
import { AgentChatWorkspace } from "../chat/AgentChatWorkspace";
import { useLuminaraAgent } from "../../hooks/useLuminaraAgent";
import { useProfile } from "../../hooks/useProfile";
import { fetchPendingApprovals } from "../../lib/api/approvals-api";
import { fetchWithFallback } from "../../lib/api/fetch-with-fallback";
import { isDemoEnabled } from "../../lib/api/honest-mode";
import { MOCK_APPROVALS } from "../../lib/api/mock-data";
import { fetchLeads } from "../../lib/api/leads-api";
import { fetchConnectors } from "../../lib/api/connectors-dashboard-api";
import type { AppView } from "./Sidebar";
import { LuminaraCopilotProvider } from "../copilotkit/LuminaraCopilotProvider";
import { UpdateBanner } from "../UpdateBanner";
import { useSidebarCollapsed } from "../../hooks/useSidebarCollapsed";
import { GlobalChatBar } from "../chat/GlobalChatBar";
import { Sidebar } from "./Sidebar";

type AppShellProps = {
  onOpenClientPortal?: () => void;
};

export function AppShell({ onOpenClientPortal }: AppShellProps = {}) {
  const { profileId, setProfileId } = useProfile();
  const [view, setView] = useState<AppView>("dashboard");
  const [version, setVersion] = useState("1.0.0");
  const [pendingApprovals, setPendingApprovals] = useState(0);
  const [pendingLeads, setPendingLeads] = useState(0);
  const [connectorsOk, setConnectorsOk] = useState(true);
  const [chatPrompt, setChatPrompt] = useState<string | null>(null);
  const agent = useLuminaraAgent(true);
  const sidebar = useSidebarCollapsed();

  const refreshBadges = useCallback(async () => {
    const [approvals, leads, connectors] = await Promise.all([
      fetchWithFallback(
        () => fetchPendingApprovals(profileId),
        isDemoEnabled() ? { approvals: MOCK_APPROVALS } : { approvals: [] }
      ),
      fetchLeads(profileId),
      fetchConnectors(profileId),
    ]);
    setPendingApprovals(approvals.approvals?.length ?? 0);
    setPendingLeads(
      leads.filter((l) => ["drafted", "researched", "approved"].includes(l.status)).length
    );
    setConnectorsOk(
      connectors.some((c) => c.auth_status === "connected")
    );
  }, [profileId]);

  useEffect(() => {
    void refreshBadges();
  }, [refreshBadges, view]);

  useEffect(() => {
    void window.luminara?.system?.getVersion?.().then(setVersion).catch(() => {});
  }, []);

  const goHome = () => setView("dashboard");

  return (
    <LuminaraCopilotProvider
      onViewReports={() => setView("reports")}
      onViewKanban={() => setView("kanban")}
    >
      <div className="flex h-screen overflow-hidden bg-[var(--bg-primary)]">
        <Sidebar
          active={view}
          onNavigate={setView}
          pendingApprovals={pendingApprovals + agent.pendingApprovals}
          pendingLeads={pendingLeads}
          connectorsOk={connectorsOk}
          profileId={profileId}
          onProfileChange={setProfileId}
          version={version}
          collapsed={sidebar.collapsed}
          onToggleCollapsed={sidebar.toggle}
        />
        <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
          <UpdateBanner />
          {view === "dashboard" && (
            <AgentChatWorkspace
              profileId={profileId}
              pendingPrompt={chatPrompt}
              onPendingPromptConsumed={() => setChatPrompt(null)}
              onViewReports={() => setView("reports")}
              onViewKanban={() => setView("kanban")}
              onViewConnectors={() => setView("connectors")}
              onViewSettings={() => setView("settings")}
            />
          )}
          {view === "kanban" && <KanbanPage profileId={profileId} />}
          {view === "qa" && (
            <QADashboard
              onViewKanban={(taskId) => {
                if (taskId) sessionStorage.setItem("luminara_kanban_focus_task", taskId);
                setView("kanban");
              }}
            />
          )}
          {view === "provenance" && <ProvenanceViewer profileId={profileId} />}
          {view === "exchange" && <ExchangeDashboard />}
          {view === "leads" && (
            <div className="flex min-h-0 flex-1 flex-col overflow-hidden">
              <Leads profileId={profileId} />
            </div>
          )}
          {view === "approvals" && (
            <div className="flex-1 overflow-auto p-6">
              <button type="button" className="btn-ghost mb-4 text-sm" onClick={goHome}>
                ← Back to agent
              </button>
              <h1 className="mb-4 font-heading text-3xl text-[var(--gold)]">Approvals</h1>
              <ApprovalInbox profileId={profileId} />
            </div>
          )}
          {view === "reports" && <Reports profileId={profileId} />}
          {view === "connectors" && <Connectors profileId={profileId} />}
          {view === "settings" && (
            <Settings
              profileId={profileId}
              onOpenClientPortal={onOpenClientPortal}
              showAdminBridge={profileId === "default" || import.meta.env.DEV}
            />
          )}
          {view !== "dashboard" && (
            <GlobalChatBar
              onAsk={(prompt) => {
                setChatPrompt(prompt);
                setView("dashboard");
              }}
            />
          )}
        </div>
      </div>
    </LuminaraCopilotProvider>
  );
}
