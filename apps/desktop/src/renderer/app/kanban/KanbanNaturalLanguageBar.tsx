import { useState } from "react";

import { orchestrateGoal } from "../../lib/api/kanban-api";

type Props = {
  profileId: string;
  board?: string;
  onCreated: () => void;
};

export function KanbanNaturalLanguageBar({ profileId, board, onCreated }: Props) {
  const [goal, setGoal] = useState("");
  const [busy, setBusy] = useState(false);

  return (
    <form
      className="flex flex-1 items-center gap-2"
      onSubmit={(e) => {
        e.preventDefault();
        if (!goal.trim()) return;
        setBusy(true);
        void orchestrateGoal(goal, profileId, board)
          .then(() => onCreated())
          .finally(() => setBusy(false));
      }}
    >
      <input
        className="flex-1 rounded-full border border-[#2a2a2a] bg-[#1a1a1a] px-4 py-2 font-body text-sm text-white placeholder:text-[#666]"
        placeholder="Ask Luminara to create tasks… (e.g. weekly intel for Acme)"
        value={goal}
        onChange={(e) => setGoal(e.target.value)}
      />
      <button
        type="submit"
        disabled={busy}
        className="rounded-full border border-[#c9a84c]/50 px-4 py-2 text-xs text-[#c9a84c] disabled:opacity-50"
      >
        {busy ? "Planning…" : "Plan"}
      </button>
    </form>
  );
}
