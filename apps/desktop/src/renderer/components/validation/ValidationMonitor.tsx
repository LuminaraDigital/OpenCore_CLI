import { useCallback, useEffect, useMemo, useState } from "react";
import {
  getConsensus,
  listArbitrationCases,
  resolveArbitration,
  type ArbitrationCase,
  type ValidationConsensus,
  type ValidatorVerdict,
} from "../../lib/api/validation-api";
import "./validation.css";

type Props = {
  taskId: string;
  assignee?: string;
  onResolved?: () => void;
};

function roleLabel(role: string): string {
  if (role === "primary") return "Primary Validator";
  if (role.includes("peer_a")) return "Client Perspective";
  if (role.includes("peer_b")) return "Specialist Lens";
  return role.replace(/_/g, " ");
}

function VerdictColumn({ verdict }: { verdict: ValidatorVerdict }) {
  const pct = Math.round(verdict.quality_score * 100);
  const badge =
    verdict.recommended_action === "approve"
      ? "approve"
      : verdict.recommended_action === "reject"
        ? "reject"
        : "review";

  return (
    <div className="validation-column">
      <h3 className="validation-column-title">{roleLabel(verdict.validator_role)}</h3>
      <span className={`validation-badge validation-badge--${badge}`}>
        {verdict.recommended_action}
      </span>
      <div className="validation-score-bar" aria-hidden>
        <div className="validation-score-fill" style={{ width: `${pct}%` }} />
      </div>
      <p className="validation-score-label">{pct}% quality</p>
      <p className="validation-reasoning">{verdict.reasoning}</p>
      <p className="validation-model">Model: {verdict.model_used}</p>
    </div>
  );
}

function ConsensusBanner({ consensus }: { consensus: ValidationConsensus }) {
  const pct = Math.round(consensus.consensus_score * 100);
  const state =
    consensus.final_verdict === "escalate"
      ? "disputed"
      : consensus.consensus_score >= 0.99
        ? "full"
        : consensus.consensus_score >= 0.66
          ? "majority"
          : "weak";

  const label =
    state === "full"
      ? "✓ Consensus Reached — Approved"
      : state === "majority"
        ? "Majority Approved — Flagged for Review"
        : state === "disputed"
          ? "Arbitration Required"
          : `Validation: ${consensus.final_verdict}`;

  return (
    <div className={`validation-consensus validation-consensus--${state}`}>
      <p className="validation-consensus-label">{label}</p>
      <div className="validation-consensus-track" aria-hidden>
        <div
          className="validation-consensus-fill"
          style={{ width: `${pct}%` }}
        />
      </div>
      <p className="validation-consensus-pct">{pct}% agreement</p>
      {consensus.dissent_summary ? (
        <p className="validation-dissent">{consensus.dissent_summary}</p>
      ) : null}
      <p className="validation-luma-preview">
        Approving this will award +{consensus.luma_credits_awarded} LUMA to{" "}
        {consensus.assignee || "assignee"}
      </p>
    </div>
  );
}

function ArbitrationPanel({
  caseData,
  onResolved,
}: {
  caseData: ArbitrationCase;
  onResolved?: () => void;
}) {
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const vc = caseData.validation_consensus;

  const resolve = useCallback(
    async (verdict: string) => {
      setBusy(true);
      try {
        await resolveArbitration(caseData.case_id, verdict, notes);
        onResolved?.();
      } finally {
        setBusy(false);
      }
    },
    [caseData.case_id, notes, onResolved],
  );

  return (
    <div className="validation-arbitration">
      <h3 className="validation-arbitration-title">Human Arbitration</h3>
      <p className="validation-dissent validation-dissent--prominent">
        {vc.dissent_summary || "Validators disagree — your decision is required."}
      </p>
      <details className="validation-arbitration-details">
        <summary>View all validator verdicts</summary>
        <div className="validation-grid validation-grid--compact">
          <VerdictColumn verdict={vc.primary_verdict} />
          <VerdictColumn verdict={vc.peer_a_verdict} />
          <VerdictColumn verdict={vc.peer_b_verdict} />
        </div>
      </details>
      <textarea
        className="validation-notes"
        placeholder="Arbitrator notes…"
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
        rows={3}
      />
      <div className="validation-arbitration-actions">
        <button
          type="button"
          className="validation-btn validation-btn--gold"
          disabled={busy}
          onClick={() => resolve("override_approve")}
        >
          Override Approve
        </button>
        <button
          type="button"
          className="validation-btn validation-btn--amber"
          disabled={busy}
          onClick={() => resolve("request_edit")}
        >
          Request Edit
        </button>
        <button
          type="button"
          className="validation-btn validation-btn--red"
          disabled={busy}
          onClick={() => resolve("reject")}
        >
          Reject
        </button>
      </div>
    </div>
  );
}

export function ValidationMonitor({ taskId, assignee, onResolved }: Props) {
  const [consensus, setConsensus] = useState<ValidationConsensus | null>(null);
  const [arbCase, setArbCase] = useState<ArbitrationCase | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const c = await getConsensus(taskId);
      setConsensus({ ...c, assignee: c.assignee || assignee });
      if (c.final_verdict === "escalate") {
        const { cases } = await listArbitrationCases();
        const match = cases.find((x) => x.task_id === taskId);
        if (match) setArbCase(match);
      } else {
        setArbCase(null);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load validation");
    }
  }, [taskId, assignee]);

  useEffect(() => {
    load();
  }, [load]);

  const grid = useMemo(() => {
    if (!consensus) return null;
    return (
      <div className="validation-grid">
        <VerdictColumn verdict={consensus.primary_verdict} />
        <VerdictColumn verdict={consensus.peer_a_verdict} />
        <VerdictColumn verdict={consensus.peer_b_verdict} />
      </div>
    );
  }, [consensus]);

  if (error) {
    return <p className="validation-error">{error}</p>;
  }

  if (!consensus) {
    return <p className="validation-loading">Loading validation…</p>;
  }

  return (
    <div className="validation-monitor">
      {grid}
      <ConsensusBanner consensus={consensus} />
      {arbCase ? (
        <ArbitrationPanel caseData={arbCase} onResolved={onResolved} />
      ) : null}
    </div>
  );
}
