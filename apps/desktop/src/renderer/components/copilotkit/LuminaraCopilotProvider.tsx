import { CopilotKit, useCoAgent } from "@copilotkit/react-core";
import type { ReactNode } from "react";

import { LUMINARA_AGENT_ID, resolveRuntimeUrl } from "../../lib/copilotkit/luminara-runtime-adapter";
import type { LuminaraAgentState } from "../../hooks/useLuminaraAgent";
import { CopilotActionsRegistrar } from "./CopilotActionsRegistrar";

const INITIAL_COAGENT: LuminaraAgentState = {
  agentStatus: "ready",
  currentTask: null,
  activeEmployees: [],
  swarmProgress: {},
  pendingApprovals: 0,
  unreadAgent: false,
};

function CoAgentSync() {
  useCoAgent<LuminaraAgentState>({
    name: LUMINARA_AGENT_ID,
    initialState: INITIAL_COAGENT,
  });
  return null;
}

export function LuminaraCopilotProvider({
  children,
  onViewReports,
  onViewKanban,
}: {
  children: ReactNode;
  onViewReports?: () => void;
  onViewKanban?: () => void;
}) {
  return (
    <CopilotKit runtimeUrl={resolveRuntimeUrl()} agent={LUMINARA_AGENT_ID} showDevConsole={false}>
      <CoAgentSync />
      <CopilotActionsRegistrar onViewReports={onViewReports} onViewKanban={onViewKanban} />
      {children}
    </CopilotKit>
  );
}
