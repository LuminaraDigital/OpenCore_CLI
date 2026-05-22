import { useCallback, useEffect, useRef, useState } from "react";

import { useCopilotRuntimeChat } from "../../hooks/useCopilotRuntimeChat";
import { useLuminaraAgent } from "../../hooks/useLuminaraAgent";
import { CopilotToolCards } from "../chat/CopilotToolCards";

const STARTER_PROMPTS = [
  "What should I work on today?",
  "Run my weekly marketing report",
  "Show leads ready for outreach",
];

function statusDot(status: string): string {
  if (status === "busy") return "bg-[var(--warning)]";
  if (status === "error") return "bg-[var(--danger)]";
  return "bg-[var(--success)]";
}

export function AgentChatPanel({
  onViewReports,
  onViewKanban,
  pendingPrompt,
  onPendingPromptConsumed,
}: {
  onViewReports?: () => void;
  onViewKanban?: () => void;
  pendingPrompt?: string | null;
  onPendingPromptConsumed?: () => void;
}) {
  const [input, setInput] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const agent = useLuminaraAgent(true);
  const chat = useCopilotRuntimeChat();

  useEffect(() => {
    void chat.refreshBackend();
  }, [chat.refreshBackend]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chat.messages, chat.toolBlocks, chat.isLoading]);

  const sendRef = useRef(chat.sendUserMessage);
  sendRef.current = chat.sendUserMessage;

  useEffect(() => {
    if (!pendingPrompt?.trim()) return;
    const text = pendingPrompt;
    onPendingPromptConsumed?.();
    void sendRef.current(text);
  }, [pendingPrompt, onPendingPromptConsumed]);

  const sendMessage = useCallback(async () => {
    const text = input.trim();
    if (!text || chat.isLoading) return;
    setInput("");
    agent.clearUnread();
    await chat.sendUserMessage(text);
  }, [input, chat, agent]);

  const busy = chat.isLoading || agent.agentStatus === "busy";
  const backendLabel =
    chat.backendOk === null
      ? "Connecting…"
      : chat.backendOk
        ? "Online"
        : "Offline — start Luminara backend";

  return (
    <aside className="luminara-copilot-panel flex w-[var(--chat-panel-width)] shrink-0 flex-col border-l border-[var(--border)] bg-[var(--bg-primary)]">
      <header className="flex items-center justify-between border-b border-[var(--border)] px-4 py-3">
        <div className="flex items-center gap-2">
          <span
            className={`h-2.5 w-2.5 rounded-full ${statusDot(agent.agentStatus)}`}
            title={backendLabel}
          />
          <div>
            <h2 className="font-heading text-lg text-[var(--gold)]">Your marketing agent</h2>
            <p className="font-body text-[10px] text-[var(--text-muted)]">{backendLabel}</p>
          </div>
        </div>
      </header>

      {agent.currentTask && (
        <p className="border-b border-[var(--border)] px-4 py-2 font-body text-xs text-[var(--text-secondary)]">
          {agent.currentTask}
        </p>
      )}

      <div className="luminara-copilot-chat mx-2 mb-2 mt-2 flex min-h-0 flex-1 flex-col">
        <div className="luminara-copilot-messages flex-1">
          {chat.messages.length === 0 && !chat.isLoading && (
            <div className="home-chat-empty">
              <p className="font-heading text-lg text-[var(--gold)]">Hi — I&apos;m Luminara</p>
              <p className="mt-2 font-body text-sm text-[var(--text-secondary)]">
                Ask about leads, ads, SEO, reports, or what needs your approval. I&apos;ll show
                results here as they happen.
              </p>
              <div className="mt-4 flex flex-col gap-2">
                {STARTER_PROMPTS.map((p) => (
                  <button
                    key={p}
                    type="button"
                    className="home-chip w-full text-left"
                    onClick={() => void chat.sendUserMessage(p)}
                  >
                    {p}
                  </button>
                ))}
              </div>
            </div>
          )}

          {chat.messages.map((line) => (
            <div
              key={line.id}
              className={`luminara-copilot-msg luminara-copilot-msg--${line.role}`}
            >
              {line.content}
            </div>
          ))}

          <CopilotToolCards
            tools={chat.toolBlocks}
            onViewReports={onViewReports}
            onViewKanban={onViewKanban}
          />

          {busy && (
            <div className="luminara-copilot-typing" aria-label="Agent working">
              <span />
              <span />
              <span />
            </div>
          )}

          {chat.error && (
            <p className="mt-2 rounded-lg border border-[var(--danger)]/30 bg-[var(--danger)]/10 px-3 py-2 text-xs text-red-200">
              {chat.error}
            </p>
          )}

          <div ref={messagesEndRef} />
        </div>

        <div className="luminara-copilot-input-wrap">
          <div className="luminara-copilot-input-row">
            <textarea
              className="luminara-copilot-input"
              placeholder="Message your marketing team…"
              rows={2}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  void sendMessage();
                }
              }}
            />
            <button
              type="button"
              className="luminara-copilot-send"
              disabled={busy || !input.trim()}
              onClick={() => void sendMessage()}
            >
              Send
            </button>
          </div>
          <p className="mt-2 text-center font-body text-[10px] text-[var(--text-muted)]">
            Keys stay on your device · Settings → API keys
          </p>
        </div>
      </div>
    </aside>
  );
}
