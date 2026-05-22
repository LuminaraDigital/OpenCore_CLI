import { useEffect, useState } from "react";

import {
  dispatcherTick,
  fetchDispatcherStatus,
  type DispatcherStatus,
} from "../../lib/api/kanban-api";

export function KanbanDispatcherPanel() {
  const [open, setOpen] = useState(false);
  const [status, setStatus] = useState<DispatcherStatus | null>(null);

  useEffect(() => {
    const load = () => void fetchDispatcherStatus().then(setStatus);
    load();
    const id = setInterval(load, 15000);
    return () => clearInterval(id);
  }, []);

  const dot = status?.running ? "bg-green-500" : "bg-red-500";

  return (
    <footer className="border-t border-[#2a2a2a] bg-[#111] text-xs text-[#aaa]">
      <button
        type="button"
        className="flex w-full items-center gap-2 px-4 py-2"
        onClick={() => setOpen(!open)}
      >
        <span className={`h-2 w-2 rounded-full ${dot}`} />
        Dispatcher {status?.running ? "Active" : "Stopped"}
        <span className="ml-auto text-[#666]">{open ? "▼" : "▲"}</span>
      </button>
      {open && status && (
        <div className="border-t border-[#2a2a2a] px-4 py-3 font-body">
          <p>PID: {status.pid ?? "—"}</p>
          <p>Uptime: {status.uptime_seconds?.toFixed(0) ?? "—"}s</p>
          <p>Claimed this session: {status.tasks_claimed_session ?? 0}</p>
          <p className="mt-2 text-[#c9a84c]">Task heartbeat</p>
          <p>
            Running: {status.heartbeat_running ?? 0} · Warned:{" "}
            <span
              className={
                (status.heartbeat_warned ?? 0) > 0 ? "text-amber-300" : undefined
              }
            >
              {status.heartbeat_warned ?? 0}
            </span>{" "}
            · Escalated:{" "}
            <span
              className={
                (status.heartbeat_escalated ?? 0) > 0 ? "text-red-300" : undefined
              }
            >
              {status.heartbeat_escalated ?? 0}
            </span>
          </p>
          <p className="text-[#666]">
            Check interval: {status.heartbeat_check_interval_seconds ?? 300}s
          </p>
          <button
            type="button"
            className="mt-2 rounded border border-[#c9a84c] px-2 py-1 text-[#c9a84c]"
            onClick={() => void dispatcherTick().then(() => fetchDispatcherStatus().then(setStatus))}
          >
            Force tick
          </button>
        </div>
      )}
    </footer>
  );
}
