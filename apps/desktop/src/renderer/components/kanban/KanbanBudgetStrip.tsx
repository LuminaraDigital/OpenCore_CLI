import { useCallback, useEffect, useState } from "react";

import { fetchBudgetSummary, type BudgetEmployee } from "../../lib/api/approvals-api";
import { friendlyError } from "../../lib/api/client";

export function KanbanBudgetStrip() {
  const [employees, setEmployees] = useState<BudgetEmployee[]>([]);
  const [month, setMonth] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    fetchBudgetSummary()
      .then((data) => {
        setEmployees(data.employees || []);
        setMonth(data.month || "");
        setError(null);
      })
      .catch((err) => setError(friendlyError(err)));
  }, []);

  useEffect(() => {
    load();
    const id = setInterval(load, 60_000);
    return () => clearInterval(id);
  }, [load]);

  if (error) {
    return (
      <p className="text-xs text-amber-300" title={error}>
        Budgets unavailable
      </p>
    );
  }

  if (!employees.length) {
    return (
      <p className="text-xs text-[#666]">
        No employees.yaml — add specialists under ~/.luminara/
      </p>
    );
  }

  return (
    <div className="flex min-w-0 flex-1 flex-wrap items-center gap-2">
      <span className="shrink-0 font-heading text-xs uppercase tracking-wide text-[#8a6e2e]">
        Team budgets
      </span>
      <span className="text-[10px] text-[#555]">{month}</span>
      {employees.map((emp) => {
        const over = emp.spent_usd >= emp.budget_usd_month;
        const warn = emp.warning || over;
        return (
          <div
            key={emp.name}
            className="flex max-w-[200px] items-center gap-2 rounded border border-[#2a2a2a] bg-[#1a1a1a] px-2 py-1"
            title={emp.role}
          >
            <span className="truncate text-[10px] text-[#ccc]">
              {emp.name.replace(/-/g, " ")}
            </span>
            <div className="h-1 w-12 overflow-hidden rounded-full bg-[#0d0d0d]">
              <div
                className={`h-full ${warn ? "bg-amber-500" : "bg-[#c9a84c]"}`}
                style={{
                  width: `${Math.min(100, emp.utilization_pct)}%`,
                }}
              />
            </div>
            <span
              className={`shrink-0 font-mono text-[10px] ${warn ? "text-amber-300" : "text-[#888]"}`}
            >
              ${emp.spent_usd.toFixed(0)}/${emp.budget_usd_month.toFixed(0)}
            </span>
          </div>
        );
      })}
    </div>
  );
}
