import { useCopilotAction } from "@copilotkit/react-core";

import { postActionResponse } from "../../lib/copilotkit/luminara-runtime-adapter";
import { ActionQueueAction } from "../copilotkit-actions/ActionQueueAction";
import { ApprovalWidget } from "../copilotkit-actions/ApprovalWidget";
import { LeadCardAction } from "../copilotkit-actions/LeadCardAction";
import { SwarmStatusAction } from "../copilotkit-actions/SwarmStatusAction";
import { KanbanAction } from "../copilotkit-actions/KanbanAction";
import { WeeklyReportAction } from "../copilotkit-actions/WeeklyReportAction";

/** Registers all generative UI actions for CopilotKit (must be inside CopilotKit provider). */
export function CopilotActionsRegistrar({
  onViewReports,
  onViewKanban,
}: {
  onViewReports?: () => void;
  onViewKanban?: () => void;
}) {
  useCopilotAction({
    name: "showLeadCard",
    description: "Display a qualified lead card in chat",
    parameters: [
      { name: "businessName", type: "string", required: true },
      { name: "website", type: "string" },
      { name: "industry", type: "string" },
      { name: "fitScore", type: "number" },
      { name: "researchNotes", type: "string" },
    ],
    render: ({ args }: { args: Record<string, unknown> }) => (
      <LeadCardAction
        businessName={String(args.businessName ?? "")}
        website={args.website ? String(args.website) : undefined}
        industry={args.industry ? String(args.industry) : undefined}
        fitScore={Number(args.fitScore ?? 5)}
        researchNotes={args.researchNotes ? String(args.researchNotes) : undefined}
      />
    ),
  });

  useCopilotAction({
    name: "requestApproval",
    description: "Pause agent and request human approval",
    parameters: [
      { name: "actionId", type: "string", required: true },
      { name: "actionType", type: "string" },
      { name: "title", type: "string", required: true },
      { name: "description", type: "string" },
      { name: "payloadPreview", type: "string" },
      { name: "fullPayload", type: "string" },
    ],
    renderAndWaitForResponse: ({
      args,
      respond,
    }: {
      args: Record<string, unknown>;
      respond?: (value: string) => void;
    }) => (
      <ApprovalWidget
        actionId={String(args.actionId ?? "")}
        actionType={args.actionType ? String(args.actionType) : undefined}
        title={String(args.title ?? "Approval")}
        description={args.description ? String(args.description) : undefined}
        payloadPreview={args.payloadPreview ? String(args.payloadPreview) : ""}
        fullPayload={args.fullPayload ? String(args.fullPayload) : undefined}
        onRespond={(decision, edited) => {
          void postActionResponse({
            actionId: String(args.actionId ?? ""),
            decision,
            editedPayload: edited ? { body: edited } : undefined,
          }).then(() => respond?.(decision));
        }}
      />
    ),
  });

  useCopilotAction({
    name: "showWeeklyReport",
    description: "Show weekly marketing intelligence mini dashboard",
    parameters: [
      { name: "sessions", type: "object" },
      { name: "conversions", type: "object" },
      { name: "adSpend", type: "object" },
      { name: "topQuery", type: "object" },
    ],
    render: ({ args }: { args: Record<string, unknown> }) => (
      <WeeklyReportAction
        sessions={args.sessions as never}
        conversions={args.conversions as never}
        adSpend={args.adSpend as never}
        topQuery={args.topQuery as never}
        onViewFullReport={onViewReports}
      />
    ),
  });

  useCopilotAction({
    name: "showActionQueue",
    description: "Show marketing action queue with quick approve",
    parameters: [{ name: "actions", type: "object[]" }],
    render: ({ args }: { args: Record<string, unknown> }) => (
      <ActionQueueAction
        actions={(args.actions as never) ?? []}
        onApproveAllSafe={() => console.info("[luminara] approve all safe")}
      />
    ),
  });

  useCopilotAction({
    name: "showKanbanUpdate",
    description: "Show mini kanban board state after creating or updating tasks",
    parameters: [
      { name: "planning", type: "object[]" },
      { name: "running", type: "object[]" },
      { name: "done", type: "object[]" },
    ],
    render: ({ args }: { args: Record<string, unknown> }) => (
      <KanbanAction
        planning={(args.planning as never) ?? []}
        running={(args.running as never) ?? []}
        done={(args.done as never) ?? []}
        onViewBoard={onViewKanban}
      />
    ),
  });

  useCopilotAction({
    name: "showSwarmStatus",
    description: "Show multi-agent swarm constellation status",
    parameters: [
      { name: "completed", type: "number" },
      { name: "total", type: "number" },
      { name: "agents", type: "object[]" },
    ],
    render: ({ args }: { args: Record<string, unknown> }) => (
      <SwarmStatusAction
        completed={Number(args.completed ?? 0)}
        total={Number(args.total ?? 0)}
        agents={(args.agents as never) ?? []}
      />
    ),
  });

  return null;
}
