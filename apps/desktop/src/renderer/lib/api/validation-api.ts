import { apiRequest } from "./client";

export type ValidatorVerdict = {
  validator_role: string;
  complete: boolean;
  quality_score: number;
  reasoning: string;
  recommended_action: string;
  model_used: string;
};

export type ValidationConsensus = {
  task_id: string;
  task_type?: string;
  assignee?: string;
  primary_verdict: ValidatorVerdict;
  peer_a_verdict: ValidatorVerdict;
  peer_b_verdict: ValidatorVerdict;
  consensus_score: number;
  final_verdict: "approved" | "needs_review" | "rejected" | "escalate";
  confidence: number;
  dissent_summary?: string | null;
  luma_credits_awarded: number;
  created_at?: string;
};

export type ArbitrationCase = {
  case_id: string;
  task_id: string;
  validation_consensus: ValidationConsensus;
  arbitration_verdict?: string | null;
  arbitrator?: string | null;
  luma_impact?: number;
  approval_id?: string | null;
};

export async function runValidation(
  taskId: string,
  body: {
    agent_output?: string;
    task_type?: string;
    board?: string;
    mock?: boolean;
  } = {},
) {
  return apiRequest<{
    ok: boolean;
    consensus: ValidationConsensus;
    approval_id?: string;
    case_id?: string;
  }>(`/validation/validate/${taskId}`, { method: "POST", body: JSON.stringify(body) });
}

export async function getConsensus(taskId: string) {
  return apiRequest<ValidationConsensus>(`/validation/consensus/${taskId}`);
}

export async function listArbitrationCases() {
  return apiRequest<{ cases: ArbitrationCase[] }>("/validation/arbitration");
}

export async function resolveArbitration(
  caseId: string,
  humanVerdict: string,
  notes = "",
) {
  return apiRequest<{ ok: boolean; case: ArbitrationCase }>(
    `/validation/arbitration/${caseId}/resolve`,
    {
      method: "POST",
      body: JSON.stringify({ human_verdict: humanVerdict, notes }),
    },
  );
}

export async function getValidationStats() {
  return apiRequest<Record<string, number | null>>("/validation/stats");
}
