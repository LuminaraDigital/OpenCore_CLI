import { useEffect, useState } from "react";

import { fetchBudgetSummary, type BudgetEmployee } from "../../lib/api/approvals-api";

type Props = {
  assignee?: string;
};

export function EmployeeBudgetBadge({ assignee }: Props) {
  const [row, setRow] = useState<BudgetEmployee | null>(null);

  useEffect(() => {
    if (!assignee) {
      setRow(null);
      return;
    }
    void fetchBudgetSummary().then((data) => {
      const hit = (data.employees || []).find((e) => e.name === assignee);
      setRow(hit || null);
    });
  }, [assignee]);

  if (!assignee || !row) return null;

  const over = row.spent_usd >= row.budget_usd_month;
  const warn = row.warning || over;

  return (
    <div className="rounded border border-[#2a2a2a] bg-[#0d0d0d] p-3">
      <p className="text-xs text-[#888]">Monthly budget — {assignee}</p>
      <p className={`mt-1 font-mono text-sm ${warn ? "text-amber-300" : "text-[#c9a84c]"}`}>
        ${row.spent_usd.toFixed(2)} spent · ${row.remaining_usd.toFixed(2)} left (
        {row.utilization_pct.toFixed(0)}%)
      </p>
      <div className="mt-2 h-2 overflow-hidden rounded-full bg-[#1a1a1a]">
        <div
          className={`h-full ${warn ? "bg-amber-500" : "bg-[#c9a84c]"}`}
          style={{ width: `${Math.min(100, row.utilization_pct)}%` }}
        />
      </div>
      {over && (
        <p className="mt-2 text-xs text-red-300">
          Over monthly cap — assign or delegate may be blocked.
        </p>
      )}
    </div>
  );
}
