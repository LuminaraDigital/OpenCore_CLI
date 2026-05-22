import { useEffect, useState } from "react";

import { createTask, fetchTemplates, runTemplate } from "../../lib/api/kanban-api";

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
  profileId: string;
  board?: string;
  onClose: () => void;
  onCreated: () => void;
};

export function KanbanAddTask({ profileId, board, onClose, onCreated }: Props) {
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [assignee, setAssignee] = useState("marketing-manager");
  const [priority, setPriority] = useState(2);
  const [template, setTemplate] = useState("");
  const [templates, setTemplates] = useState<string[]>([]);

  useEffect(() => {
    void fetchTemplates().then((r) => setTemplates(r.templates));
  }, []);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70">
      <div className="w-full max-w-lg rounded-lg border border-[#2a2a2a] bg-[#1a1a1a] p-6">
        <h2 className="font-heading text-xl text-[#c9a84c]">New task</h2>
        <div className="mt-4 space-y-3">
          <input
            className="w-full rounded border border-[#2a2a2a] bg-[#0d0d0d] p-2"
            placeholder="Title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <textarea
            className="h-24 w-full rounded border border-[#2a2a2a] bg-[#0d0d0d] p-2 text-sm"
            placeholder="Description"
            value={body}
            onChange={(e) => setBody(e.target.value)}
          />
          <select
            className="w-full rounded border border-[#2a2a2a] bg-[#0d0d0d] p-2"
            value={assignee}
            onChange={(e) => setAssignee(e.target.value)}
          >
            {EMPLOYEES.map((e) => (
              <option key={e} value={e}>
                {e}
              </option>
            ))}
          </select>
          <input
            type="range"
            min={1}
            max={5}
            value={priority}
            onChange={(e) => setPriority(Number(e.target.value))}
          />
          <select
            className="w-full rounded border border-[#2a2a2a] bg-[#0d0d0d] p-2 text-sm"
            value={template}
            onChange={(e) => setTemplate(e.target.value)}
          >
            <option value="">No template</option>
            {templates.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>
        <div className="mt-6 flex justify-end gap-2">
          <button type="button" className="text-[#888]" onClick={onClose}>
            Cancel
          </button>
          <button
            type="button"
            className="rounded bg-[#c9a84c] px-4 py-2 text-sm text-[#0d0d0d]"
            onClick={() => {
              if (template) {
                void runTemplate(template, profileId, board, { week: "this week" }).then(() => {
                  onCreated();
                  onClose();
                });
              } else {
                void createTask({
                  title,
                  body,
                  assignee,
                  priority,
                  tenant: profileId,
                  board,
                }).then(() => {
                  onCreated();
                  onClose();
                });
              }
            }}
          >
            Create
          </button>
        </div>
      </div>
    </div>
  );
}
