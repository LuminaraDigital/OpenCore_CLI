import type { ToolCallBlock } from "../../lib/copilotkit/copilot-stream";
import { ActionQueueAction } from "../copilotkit-actions/ActionQueueAction";
import { ApprovalWidget } from "../copilotkit-actions/ApprovalWidget";
import { DangerousToolConfirmCard } from "../copilotkit-actions/DangerousToolConfirmCard";
import { KanbanAction } from "../copilotkit-actions/KanbanAction";
import { LeadCardAction } from "../copilotkit-actions/LeadCardAction";
import { SwarmStatusAction } from "../copilotkit-actions/SwarmStatusAction";
import {
  WeeklyReportAction,
  type MetricBlock,
} from "../copilotkit-actions/WeeklyReportAction";

type Props = {
  tools: ToolCallBlock[];
  onViewReports?: () => void;
  onViewKanban?: () => void;
};

export function CopilotToolCards({ tools, onViewReports, onViewKanban }: Props) {
  return (
    <>
      {tools.map((t) => (
        <div key={t.id} className="my-2">
          <ToolCard tool={t} onViewReports={onViewReports} onViewKanban={onViewKanban} />
        </div>
      ))}
    </>
  );
}

function asMetric(v: unknown): MetricBlock {
  const o = (v && typeof v === "object" ? v : {}) as Record<string, unknown>;
  const trend = o.trend === "up" || o.trend === "down" ? o.trend : "flat";
  return {
    value: (o.value as number | string) ?? "—",
    delta: Number(o.delta ?? 0),
    trend,
  };
}

function ToolCard({
  tool,
  onViewReports,
  onViewKanban,
}: {
  tool: ToolCallBlock;
  onViewReports?: () => void;
  onViewKanban?: () => void;
}) {
  const a = tool.args;

  switch (tool.name) {
    case "showLeadCard":
      return (
        <LeadCardAction
          businessName={String(a.businessName ?? "")}
          website={a.website ? String(a.website) : undefined}
          industry={a.industry ? String(a.industry) : undefined}
          fitScore={Number(a.fitScore ?? 5)}
          researchNotes={a.researchNotes ? String(a.researchNotes) : undefined}
        />
      );
    case "requestToolConfirmation":
      return (
        <DangerousToolConfirmCard
          actionId={String(a.actionId ?? tool.id)}
          actionType={a.actionType ? String(a.actionType) : undefined}
          title={String(a.title ?? "Confirm action")}
          description={a.description ? String(a.description) : undefined}
          payloadPreview={a.payloadPreview ? String(a.payloadPreview) : undefined}
          fullPayload={a.fullPayload ? String(a.fullPayload) : undefined}
        />
      );
    case "requestApproval":
      return (
        <ApprovalWidget
          actionId={String(a.actionId ?? tool.id)}
          actionType={a.actionType ? String(a.actionType) : undefined}
          title={String(a.title ?? "Approval needed")}
          description={a.description ? String(a.description) : undefined}
          payloadPreview={String(a.payloadPreview ?? "")}
          fullPayload={a.fullPayload ? String(a.fullPayload) : undefined}
          onRespond={() => undefined}
        />
      );
    case "showActionQueue":
      return (
        <ActionQueueAction actions={(a.actions as []) ?? []} />
      );
    case "showWeeklyReport":
      return (
        <WeeklyReportAction
          sessions={asMetric(a.sessions)}
          conversions={asMetric(a.conversions)}
          adSpend={asMetric(a.adSpend)}
          topQuery={asMetric(a.topQuery)}
          onViewFullReport={onViewReports}
        />
      );
    case "showKanbanUpdate":
      return (
        <KanbanAction
          planning={(a.planning as []) ?? []}
          running={(a.running as []) ?? []}
          done={(a.done as []) ?? []}
          onViewBoard={onViewKanban}
        />
      );
    case "showSwarmStatus":
      return (
        <SwarmStatusAction
          completed={Number(a.completed ?? 0)}
          total={Number(a.total ?? 1)}
          agents={(a.agents as []) ?? []}
        />
      );
    case "showAgentTool": {
      const name = String(a.name ?? "tool");
      const args = (a.args && typeof a.args === "object" ? a.args : {}) as Record<
        string,
        unknown
      >;
      const query = args.query ?? args.url ?? args.q;
      const auto = Boolean(a.auto);
      return (
        <div className="luminara-action-card border border-[var(--gold-dim)]/40">
          <p className="luminara-action-label text-[var(--gold-light)]">
            {auto ? "Auto · " : "Tool · "}
            {name}
          </p>
          {query != null && (
            <p className="mt-1 font-body text-xs text-[var(--text-secondary)]">
              {String(query)}
            </p>
          )}
        </div>
      );
    }
    default:
      return (
        <div className="luminara-action-card">
          <p className="luminara-action-label">{tool.name}</p>
          <pre className="mt-2 overflow-x-auto font-mono text-xs text-[var(--text-muted)]">
            {JSON.stringify(a, null, 2)}
          </pre>
        </div>
      );
  }
}
