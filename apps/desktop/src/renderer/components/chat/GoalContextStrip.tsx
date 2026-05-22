import { useEffect, useState } from "react";

import { apiRequest } from "../../lib/api/client";

type StackRow = { level: string; label: string; text: string };

type Props = { profileId: string };

/** Compact Paperclip-style goal breadcrumb — no extra sidebar page. */
export function GoalContextStrip({ profileId }: Props) {
  const [mission, setMission] = useState<string | null>(null);
  const [project, setProject] = useState<string | null>(null);

  useEffect(() => {
    void apiRequest<{ stack: StackRow[] }>(
      `/intelligence/goal-context?profile_id=${encodeURIComponent(profileId)}`
    )
      .then((data) => {
        const rows = data.stack ?? [];
        setMission(rows.find((r) => r.level === "company_mission")?.text ?? null);
        setProject(rows.find((r) => r.level === "project_goal")?.text ?? null);
      })
      .catch(() => {
        setMission(null);
        setProject(null);
      });
  }, [profileId]);

  if (!mission) return null;

  return (
    <div
      className="hidden shrink-0 border-b border-[var(--border)]/60 bg-[var(--bg-secondary)]/80 px-6 py-2 text-xs text-[var(--text-muted)] md:block"
      title={project ?? undefined}
    >
      <span className="text-[var(--gold-light)]">◎</span> {mission.slice(0, 72)}
      {mission.length > 72 ? "…" : ""}
      {project && (
        <>
          {" "}
          <span className="text-[var(--text-muted)]">→</span>{" "}
          <span className="text-[var(--text-secondary)]">{project.slice(0, 48)}</span>
        </>
      )}
    </div>
  );
}
