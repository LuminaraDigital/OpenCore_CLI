import { useEffect, useState } from "react";

import type { UpdateInfo } from "../../shared/types";

export function UpdateBanner() {
  const [ready, setReady] = useState<UpdateInfo | null>(null);

  useEffect(() => {
    const unsubReady = window.luminara?.updates?.onUpdateReady?.((info) => {
      setReady(info);
    });
    if (!unsubReady) return;
    return () => {
      unsubReady();
    };
  }, []);

  if (!ready) return null;

  return (
    <div
      role="status"
      className="flex shrink-0 items-center justify-between gap-4 border-b border-[var(--gold)]/30 bg-[#1a1608] px-4 py-2 text-sm"
    >
      <span className="font-body text-[var(--text-secondary)]">
        A Luminara update is ready
        {ready.version ? ` (${ready.version})` : ""}. Restart to install.
      </span>
      <button
        type="button"
        className="rounded border border-[var(--gold)] px-3 py-1 font-body text-[var(--gold)] transition hover:bg-[var(--gold)]/10"
        onClick={() => void window.luminara.updates.installUpdate()}
      >
        Restart now
      </button>
    </div>
  );
}
