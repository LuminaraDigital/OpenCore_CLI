import { useCallback, useEffect, useState } from "react";

import { friendlyError } from "../../lib/api/client";
import {
  fetchProvenanceChain,
  generateProvenanceReport,
  provenanceReportDownloadUrl,
  recordIcon,
  recordTypeLabel,
  verifyProvenanceChain,
  type ChainVerification,
  type ProvenanceRecord,
} from "../../lib/api/provenance-api";
import "./provenance.css";

type Props = {
  profileId?: string;
};

function summaryLine(rec: ProvenanceRecord): string {
  const p = rec.payload;
  if (rec.record_type === "task_created") {
    return `Task ${p.task_id} · ${p.assignee || "agent"}`;
  }
  if (rec.record_type === "credit_awarded") {
    return `+${p.credits} LUMA · ${p.employee_name}`;
  }
  if (rec.record_type === "validation_verdict") {
    return `${p.final_verdict} · consensus ${p.consensus_score}`;
  }
  return JSON.stringify(p).slice(0, 80);
}

export function ProvenanceViewer({ profileId: initialProfile = "default" }: Props) {
  const [profileId, setProfileId] = useState(initialProfile);
  const [records, setRecords] = useState<ProvenanceRecord[]>([]);
  const [verification, setVerification] = useState<ChainVerification | null>(null);
  const [expanded, setExpanded] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [chain, verify] = await Promise.all([
        fetchProvenanceChain(profileId, 100, 0),
        verifyProvenanceChain(profileId),
      ]);
      setRecords(chain.records);
      setVerification(verify);
    } catch (err) {
      setError(friendlyError(err));
    }
  }, [profileId]);

  useEffect(() => {
    setProfileId(initialProfile);
  }, [initialProfile]);

  useEffect(() => {
    void load();
  }, [load]);

  const tamperedPos = verification?.first_tampered_position;

  const reportHash =
    records.length > 0
      ? records.map((r) => r.record_hash).join("")
      : "";

  const onDownloadReport = async () => {
    const end = new Date();
    const start = new Date();
    start.setDate(start.getDate() - 30);
    await generateProvenanceReport(
      profileId,
      start.toISOString().slice(0, 10),
      end.toISOString().slice(0, 10),
    );
    window.open(provenanceReportDownloadUrl(profileId), "_blank");
  };

  const onCopyHash = async () => {
    const hash = records.map((r) => r.record_hash).join("");
    await navigator.clipboard.writeText(hash);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="provenance-viewer">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <h1>Provenance Chain</h1>
        <label className="text-xs text-[#888]">
          Profile{" "}
          <input
            className="provenance-profile-select ml-2"
            value={profileId}
            onChange={(e) => setProfileId(e.target.value)}
          />
        </label>
      </header>

      {verification && (
        <div
          className={`provenance-status-bar ${
            verification.valid ? "provenance-status-bar--valid" : "provenance-status-bar--invalid"
          }`}
        >
          <span>{verification.valid ? "🛡" : "⚠"}</span>
          <div>
            <strong>
              {verification.records_verified} / {records.length} records verified
            </strong>
            <p className="text-sm text-[#aaa] m-0 mt-1">{verification.message}</p>
            {!verification.valid && tamperedPos != null && (
              <p className="text-sm text-[#e85454] m-0 mt-1">
                Tampering detected at chain position {tamperedPos}
              </p>
            )}
          </div>
        </div>
      )}

      <div className="provenance-toolbar">
        <button type="button" className="provenance-btn provenance-btn--gold" onClick={() => void onDownloadReport()}>
          Download Provenance Report
        </button>
        <button type="button" className="provenance-btn provenance-btn--ghost" onClick={() => void onCopyHash()}>
          {copied ? "Copied!" : "Copy Chain Hash"}
        </button>
        <button type="button" className="provenance-btn provenance-btn--ghost" onClick={() => void load()}>
          Refresh
        </button>
      </div>

      {error && <p className="text-sm text-[#e85454]">{error}</p>}

      <div className="provenance-timeline">
        {records.map((rec) => {
          const isTampered =
            tamperedPos != null && rec.chain_position >= tamperedPos && !verification?.valid;
          const open = expanded === rec.record_id;
          return (
            <div
              key={rec.record_id}
              className={`provenance-node ${isTampered ? "provenance-node--tampered" : ""}`}
            >
              <div
                className="provenance-node-header"
                onClick={() => setExpanded(open ? null : rec.record_id)}
                onKeyDown={(e) => e.key === "Enter" && setExpanded(open ? null : rec.record_id)}
                role="button"
                tabIndex={0}
              >
                <div>
                  <p className="provenance-node-title">
                    {recordIcon(rec.record_type)} {recordTypeLabel(rec.record_type)}
                  </p>
                  <p className="text-xs text-[#ccc] mt-1">{summaryLine(rec)}</p>
                </div>
                <span className="provenance-node-time">{rec.created_at}</span>
              </div>
              {open && (
                <div className="provenance-node-detail">
                  <p>position: {rec.chain_position}</p>
                  <p>payload_hash: {rec.payload_hash}</p>
                  <p>record_hash: {rec.record_hash}</p>
                  <p>previous_hash: {rec.previous_hash.slice(0, 24)}…</p>
                  <pre className="mt-2 whitespace-pre-wrap">
                    {JSON.stringify(rec.payload, null, 2)}
                  </pre>
                </div>
              )}
            </div>
          );
        })}
        {records.length === 0 && (
          <p className="text-sm text-[#666]">No provenance records for this profile yet.</p>
        )}
      </div>
    </div>
  );
}
