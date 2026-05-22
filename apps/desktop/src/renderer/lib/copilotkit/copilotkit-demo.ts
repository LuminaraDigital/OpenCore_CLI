/**
 * Offline demo driver — scripted conversation when backend is unreachable.
 * Mirrors backend demo script for UI-only showcases.
 */

import type { ActionResponsePayload } from "./luminara-runtime-adapter";

export type DemoStep =
  | { kind: "text"; content: string }
  | { kind: "action"; name: string; args: Record<string, unknown> };

export const DEMO_SCRIPT: DemoStep[] = [
  {
    kind: "text",
    content:
      "Welcome to Luminara. I'll show leads, approvals, reports, action queues, and swarm status — all live in chat.",
  },
  {
    kind: "action",
    name: "showLeadCard",
    args: {
      businessName: "Harbour & Co. Dental",
      website: "https://harbourdental.example",
      industry: "Healthcare",
      fitScore: 9,
      researchNotes: "Strong local SEO, no paid search — high intent for agency support.",
    },
  },
  {
    kind: "action",
    name: "requestApproval",
    args: {
      actionId: "demo-approval-1",
      actionType: "SEND_EMAIL",
      title: "Send outreach email",
      description: "Cold email to Harbour & Co. Dental",
      payloadPreview: "Subject: Quick win for Harbour Dental local visibility…",
      fullPayload:
        "Subject: Quick win for Harbour Dental local visibility\n\nHi Sarah,\nWe noticed your team ranks well organically but…",
    },
  },
  {
    kind: "action",
    name: "showWeeklyReport",
    args: {
      sessions: { value: 12480, delta: 8.2, trend: "up" },
      conversions: { value: 342, delta: -2.1, trend: "down" },
      adSpend: { value: 4200, delta: 5.0, trend: "up" },
      topQuery: { value: "emergency dentist near me", delta: 0, trend: "flat" },
    },
  },
  {
    kind: "action",
    name: "showActionQueue",
    args: {
      actions: [
        { id: "a1", type: "SEO", title: "Publish FAQ schema", impact: "HIGH", risk: "LOW" },
        { id: "a2", type: "ADS", title: "Pause underperforming ad set", impact: "MEDIUM", risk: "LOW" },
        { id: "a3", type: "EMAIL", title: "Send nurture sequence", impact: "HIGH", risk: "MEDIUM" },
        { id: "a4", type: "CONTENT", title: "Refresh service page copy", impact: "MEDIUM", risk: "LOW" },
        { id: "a5", type: "REPORT", title: "Export client PDF", impact: "LOW", risk: "LOW" },
      ],
    },
  },
  {
    kind: "action",
    name: "showSwarmStatus",
    args: {
      completed: 3,
      total: 7,
      agents: [
        { id: "lead-gen", name: "Lead Gen", status: "done" },
        { id: "seo", name: "SEO", status: "thinking" },
        { id: "ads", name: "Ads", status: "executing" },
        { id: "content", name: "Content", status: "idle" },
      ],
    },
  },
  { kind: "text", content: "Demo complete. Your marketing team is ready when you connect live agents." },
];

export function sleep(ms: number): Promise<void> {
  return new Promise((r) => setTimeout(r, ms));
}

export type DemoCallbacks = {
  onText: (content: string) => Promise<void>;
  onAction: (name: string, args: Record<string, unknown>) => Promise<void>;
};

export async function runDemoScript(callbacks: DemoCallbacks): Promise<void> {
  for (const step of DEMO_SCRIPT) {
    if (step.kind === "text") {
      await callbacks.onText(step.content);
    } else {
      await callbacks.onAction(step.name, step.args);
    }
    await sleep(600);
  }
}

export function demoActionResponse(
  payload: ActionResponsePayload
): void {
  console.info("[copilot-demo] action response", payload);
}
