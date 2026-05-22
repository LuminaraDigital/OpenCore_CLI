import { useEffect, useState } from "react";

import { fetchBudgetSummary, type BudgetEmployee } from "../../lib/api/approvals-api";
import { friendlyError } from "../../lib/api/client";

export function BudgetSummary() {
  const [employees, setEmployees] = useState<BudgetEmployee[]>([]);
  const [month, setMonth] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchBudgetSummary()
      .then((data) => {
        setEmployees(data.employees || []);
        setMonth(data.month || "");
      })
      .catch((err) => setError(friendlyError(err)));
  }, []);

  if (error) {
    return (
      <aside className="rounded-xl border border-red-900/50 bg-red-950/20 p-4">
        <p className="font-body text-sm text-red-200">{error}</p>
      </aside>
    );
  }

  return (
    <aside className="rounded-xl border border-luminara-border bg-luminara-surface/60 p-4">
      <h2 className="font-display text-lg text-luminara-gold">Team budgets</h2>
      <p className="font-body text-xs text-luminara-muted">{month}</p>
      <ul className="mt-3 space-y-3">
        {employees.map((emp) => (
          <li key={emp.name}>
            <div className="flex justify-between font-body text-sm">
              <span className="text-white/90">{emp.name}</span>
              <span className={emp.warning ? "text-amber-300" : "text-luminara-muted"}>
                ${emp.spent_usd.toFixed(2)} / ${emp.budget_usd_month.toFixed(0)}
              </span>
            </div>
            <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-black/40">
              <div
                className={`h-full ${emp.warning ? "bg-amber-500" : "bg-luminara-gold"}`}
                style={{ width: `${Math.min(100, emp.utilization_pct)}%` }}
              />
            </div>
          </li>
        ))}
      </ul>
    </aside>
  );
}
