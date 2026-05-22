/**
 * Append-only audit trail (matches services/audit_log.py global.jsonl format).
 */

import { randomUUID } from "node:crypto";
import fs from "node:fs";
import path from "node:path";

import { getLuminaraHome } from "./paths.js";

export function logAudit(
  actionType: string,
  payloadSummary: string,
  outcome = "ok"
): void {
  const entry = {
    id: randomUUID(),
    action_type: actionType,
    actor: "luminara-desktop",
    payload_summary: payloadSummary,
    outcome,
    created_at: new Date().toISOString(),
    profile_id: null,
    approval_id: null,
  };
  const logPath = path.join(
    getLuminaraHome(),
    "governance",
    "audit",
    "global.jsonl"
  );
  fs.mkdirSync(path.dirname(logPath), { recursive: true });
  fs.appendFileSync(logPath, `${JSON.stringify(entry)}\n`, "utf-8");
}
