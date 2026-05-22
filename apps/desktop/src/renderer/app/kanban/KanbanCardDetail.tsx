import { useEffect, useState } from "react";

import {
  addComment,
  assignTask,
  blockTask,
  fetchTask,
  patchTask,
  unblockTask,
  type KanbanTask,
} from "../../lib/api/kanban-api";
import { EmployeeBudgetBadge } from "../../components/kanban/EmployeeBudgetBadge";
import { ValidationMonitor } from "../../components/validation/ValidationMonitor";
import { KanbanDiffViewer } from "./KanbanDiffViewer";

const EMPLOYEES = [
  "lead-gen-specialist",
  "sales-coach",
  "seo-specialist",
  "ads-manager",
  "analytics-analyst",
  "content-strategist",
  "marketing-manager",
];

type Props = {
  task: KanbanTask;
  profileId: string;
  board?: string;
  onClose: () => void;
  onUpdated: () => void;
};

export function KanbanCardDetail({ task: initial, profileId, board, onClose, onUpdated }: Props) {
  const [task, setTask] = useState(initial);
  const [body, setBody] = useState(initial.body || "");
  const [comment, setComment] = useState("");
  const [blockReason, setBlockReason] = useState("");

  useEffect(() => {
    void fetchTask(initial.id, board).then(setTask);
  }, [initial.id, board]);

  return (
    <aside className="fixed right-0 top-0 z-40 flex h-full w-[420px] flex-col border-l border-[#2a2a2a] bg-[#111] shadow-2xl">
      <header className="flex items-center justify-between border-b border-[#2a2a2a] p-4">
        <div>
          <p className="font-mono text-xs text-[#8a6e2e]">{task.id}</p>
          <p className="font-heading text-lg text-[#c9a84c]">{task.status}</p>
        </div>
        <button type="button" className="text-[#888]" onClick={onClose}>
          ✕
        </button>
      </header>
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {task.assignee && <EmployeeBudgetBadge assignee={task.assignee} />}
        <label className="block text-xs text-[#888]">
          Assignee
          <select
            className="mt-1 w-full rounded border border-[#2a2a2a] bg-[#1a1a1a] p-2 text-sm"
            value={task.assignee || ""}
            onChange={(e) => {
              void assignTask(task.id, e.target.value, board)
                .then((res) => {
                  if (res && typeof res === "object" && "budget_blocked" in res && res.budget_blocked) {
                    window.alert(String((res as { stderr?: string }).stderr || "Budget exceeded"));
                    return;
                  }
                  onUpdated();
                })
                .catch((err) => window.alert(String(err)));
            }}
          >
            <option value="">—</option>
            {EMPLOYEES.map((e) => (
              <option key={e} value={e}>
                {e}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-xs text-[#888]">
          Body
          <textarea
            className="mt-1 h-32 w-full rounded border border-[#2a2a2a] bg-[#1a1a1a] p-2 font-body text-sm"
            value={body}
            onChange={(e) => setBody(e.target.value)}
          />
        </label>
        <button
          type="button"
          className="rounded bg-[#c9a84c] px-3 py-1 text-xs text-[#0d0d0d]"
          onClick={() => void patchTask(task.id, { body, board }).then(onUpdated)}
        >
          Save
        </button>
        <KanbanDiffViewer task={task} profileId={profileId} />
        {(task.status === "blocked" ||
          (task.events || []).some((e) => e.kind === "multi_party_validation")) && (
          <section className="-mx-4">
            <h4 className="px-4 font-heading text-sm text-[#c9a84c]">Validation</h4>
            <ValidationMonitor
              taskId={task.id}
              assignee={task.assignee}
              onResolved={onUpdated}
            />
          </section>
        )}
        <section>
          <h4 className="font-heading text-sm text-[#c9a84c]">Live log</h4>
          <pre className="mt-2 max-h-40 overflow-auto rounded bg-[#0d0d0d] p-2 text-[10px] text-[#aaa]">
            {task.logs_tail || "No worker log yet."}
          </pre>
        </section>
        <section>
          <h4 className="font-heading text-sm text-[#c9a84c]">Comments</h4>
          <ul className="mt-2 space-y-2">
            {(task.comments || []).map((c) => (
              <li
                key={c.id}
                className={`rounded p-2 text-xs ${
                  c.author === "You" ? "ml-4 bg-[#c9a84c]/20" : "mr-4 bg-[#1a1a1a]"
                }`}
              >
                <strong>{c.author}</strong>: {c.body}
              </li>
            ))}
          </ul>
          <textarea
            className="mt-2 w-full rounded border border-[#2a2a2a] bg-[#1a1a1a] p-2 text-sm"
            placeholder="Leave a note…"
            value={comment}
            onChange={(e) => setComment(e.target.value)}
          />
          <button
            type="button"
            className="mt-2 text-xs text-[#c9a84c]"
            onClick={() =>
              void addComment(task.id, "You", comment, board).then(() => {
                setComment("");
                onUpdated();
              })
            }
          >
            Send
          </button>
        </section>
      </div>
      <footer className="border-t border-[#2a2a2a] p-4 space-y-2">
        <input
          className="w-full rounded border border-[#2a2a2a] bg-[#1a1a1a] p-2 text-sm"
          placeholder="Block reason"
          value={blockReason}
          onChange={(e) => setBlockReason(e.target.value)}
        />
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            className="rounded border border-[#e85454] px-2 py-1 text-xs text-[#e85454]"
            onClick={() => void blockTask(task.id, blockReason || "Blocked", board).then(onUpdated)}
          >
            Block
          </button>
          <button
            type="button"
            className="rounded border border-[#888] px-2 py-1 text-xs"
            onClick={() => void unblockTask(task.id, board).then(onUpdated)}
          >
            Unblock
          </button>
        </div>
      </footer>
    </aside>
  );
}
