import { useCallback, useEffect, useState } from "react";

import {
  approveAllSafe,
  approveItem,
  editAndApprove,
  fetchApprovalHistory,
  fetchPendingApprovals,
  rejectItem,
  type ApprovalItem,
} from "../../lib/api/approvals-api";
import { friendlyError } from "../../lib/api/client";
import { ApprovalCard } from "./ApprovalCard";
import { ApprovalEditModal } from "./ApprovalEditModal";

type Tab = "pending" | "history";

export function ApprovalInbox({ profileId }: { profileId?: string }) {
  const [tab, setTab] = useState<Tab>("pending");
  const [pending, setPending] = useState<ApprovalItem[]>([]);
  const [history, setHistory] = useState<ApprovalItem[]>([]);
  const [filterType, setFilterType] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [editItem, setEditItem] = useState<ApprovalItem | null>(null);

  const refresh = useCallback(async () => {
    setError(null);
    try {
      const [p, h] = await Promise.all([
        fetchPendingApprovals(profileId),
        fetchApprovalHistory(profileId),
      ]);
      setPending(p.approvals);
      setHistory(h.history);
    } catch (err) {
      setError(friendlyError(err));
    }
  }, [profileId]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const list = tab === "pending" ? pending : history;
  const filtered = filterType ? list.filter((i) => i.type === filterType) : list;

  const handleApprove = async (id: string) => {
    setBusyId(id);
    try {
      await approveItem(id);
      await refresh();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusyId(null);
    }
  };

  const handleReject = async (id: string) => {
    const reason = window.prompt("Reason for rejection (optional):") || "Rejected by user";
    setBusyId(id);
    try {
      await rejectItem(id, reason);
      await refresh();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusyId(null);
    }
  };

  const handleEditSave = async (body: string, payload: Record<string, unknown>) => {
    if (!editItem) return;
    setBusyId(editItem.id);
    try {
      await editAndApprove(editItem.id, payload);
      setEditItem(null);
      await refresh();
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <section className="flex flex-col gap-4">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setTab("pending")}
            className={`rounded-lg px-4 py-2 font-body text-sm ${
              tab === "pending"
                ? "bg-luminara-gold text-luminara-bg"
                : "border border-luminara-border text-white/80"
            }`}
          >
            Pending {pending.length > 0 ? `(${pending.length})` : ""}
          </button>
          <button
            type="button"
            onClick={() => setTab("history")}
            className={`rounded-lg px-4 py-2 font-body text-sm ${
              tab === "history"
                ? "bg-luminara-gold text-luminara-bg"
                : "border border-luminara-border text-white/80"
            }`}
          >
            History
          </button>
        </div>
        {tab === "pending" && (
          <button
            type="button"
            onClick={() => void approveAllSafe(profileId).then(refresh)}
            className="rounded-lg border border-luminara-gold/50 px-3 py-2 font-body text-sm text-luminara-gold hover:bg-luminara-gold/10"
          >
            Approve All Safe Actions
          </button>
        )}
      </header>

      <div className="flex flex-wrap gap-2">
        <select
          value={filterType}
          onChange={(e) => setFilterType(e.target.value)}
          className="rounded-lg border border-luminara-border bg-black/40 px-3 py-2 font-body text-sm"
        >
          <option value="">All types</option>
          <option value="SEND_EMAIL">Email</option>
          <option value="GENERATE_REPORT">Report</option>
          <option value="RESEARCH_LEAD">Research</option>
          <option value="CHANGE_AD">Ads</option>
        </select>
      </div>

      {error && <p className="font-body text-sm text-red-300">{error}</p>}

      {filtered.length === 0 ? (
        <p className="rounded-xl border border-dashed border-luminara-border p-8 text-center font-body text-luminara-muted">
          Luminara is working on your next batch. Check back soon.
        </p>
      ) : (
        <div className="space-y-4">
          {filtered.map((item) => (
            <ApprovalCard
              key={item.id}
              item={item}
              busy={busyId === item.id}
              onApprove={() => void handleApprove(item.id)}
              onEdit={() => setEditItem(item)}
              onReject={() => void handleReject(item.id)}
            />
          ))}
        </div>
      )}

      <ApprovalEditModal
        item={editItem}
        open={Boolean(editItem)}
        onClose={() => setEditItem(null)}
        onSave={(body, payload) => void handleEditSave(body, payload)}
        saving={Boolean(busyId && editItem && busyId === editItem.id)}
      />
    </section>
  );
}
