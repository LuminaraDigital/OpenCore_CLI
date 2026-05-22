import { useCallback, useEffect, useRef, useState } from "react";



import { useCopilotRuntimeChat } from "../../hooks/useCopilotRuntimeChat";

import { useGoogleConnector } from "../../hooks/useGoogleConnector";

import { useLuminaraAgent } from "../../hooks/useLuminaraAgent";

import { CopilotToolCards } from "./CopilotToolCards";

import { GoalContextStrip } from "./GoalContextStrip";



const QUICK_ACTIONS = [

  {

    id: "intake",

    label: "Add a business URL",

    prompt:

      "Intake this business from their website and draft outreach that explains how Luminara Digital helps them grow: paste URL after this message",

  },

  {

    id: "find",

    label: "Find 10 leads",

    prompt: "Find 10 new leads that match my Business DNA in Melbourne",

  },

  {

    id: "variants",

    label: "3 email options",

    prompt: "Write 3 A/B email variants for my best drafted lead",

  },

  {

    id: "html",

    label: "Gold HTML email",

    prompt:
      "Draft outreach for my top lead using the 3D interactive black and gold HTML email template for Luminara Digital",

  },

  {

    id: "sequence",

    label: "Day 3/7/14 emails",

    prompt: "Apply legal sequence to 12 leads and preview the campaign schedule",

  },

  {

    id: "followups",

    label: "Queue follow-ups",

    prompt: "Queue due follow-ups for my profile",

  },

  {

    id: "approvals",

    label: "What needs approval?",

    prompt: "What needs my approval right now?",

  },

  {

    id: "report",

    label: "Weekly report",

    prompt: "Summarize my marketing performance this week",

  },

];



type Props = {

  profileId: string;

  pendingPrompt?: string | null;

  onPendingPromptConsumed?: () => void;

  onViewReports?: () => void;

  onViewKanban?: () => void;

  onViewConnectors?: () => void;

  onViewSettings?: () => void;

};



function statusDot(status: string): string {

  if (status === "busy") return "bg-[var(--warning)]";

  if (status === "error") return "bg-[var(--danger)]";

  return "bg-[var(--success)]";

}



export function AgentChatWorkspace({

  profileId,

  pendingPrompt,

  onPendingPromptConsumed,

  onViewReports,

  onViewKanban,

  onViewConnectors,

  onViewSettings,

}: Props) {

  const [input, setInput] = useState("");

  const [googleConfigured, setGoogleConfigured] = useState<boolean | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const agent = useLuminaraAgent(true);

  const chat = useCopilotRuntimeChat();

  const google = useGoogleConnector(profileId);



  useEffect(() => {

    void chat.refreshBackend();

    void window.luminara?.secrets

      ?.list()

      .then((rows) =>

        setGoogleConfigured(

          rows.some((r) => r.envVar === "GOOGLE_OAUTH_CLIENT_ID" && r.isSet)

        )

      )

      .catch(() => setGoogleConfigured(false));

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

  const hasThread = chat.messages.length > 0 || chat.toolBlocks.length > 0;

  const backendLabel =

    chat.backendOk === null

      ? "Connecting…"

      : chat.backendOk

        ? "Online"

        : "Start the Luminara backend in Settings";



  return (

    <div className="agent-workspace flex h-full min-h-0 flex-col">

      <header className="agent-workspace-top flex shrink-0 items-center justify-between px-6 py-3">

        <div className="flex items-center gap-2">

          <span className={`h-2 w-2 rounded-full ${statusDot(agent.agentStatus)}`} />

          <span className="font-body text-xs text-[var(--text-muted)]">{backendLabel}</span>

          {agent.currentTask && (

            <span className="font-body text-xs text-[var(--gold-light)]">· {agent.currentTask}</span>

          )}

        </div>

        <div className="flex items-center gap-2">

          {onViewSettings && (

            <button type="button" className="home-chip text-xs" onClick={onViewSettings}>

              Setup

            </button>

          )}

        </div>

      </header>



      <GoalContextStrip profileId={profileId} />



      <div className="agent-workspace-body flex min-h-0 flex-1 flex-col">

        <div className="agent-thread-wrap mx-auto flex w-full max-w-3xl min-h-0 flex-1 flex-col px-6">

          {!hasThread && (

            <div className="agent-hero shrink-0 pt-6 pb-4 text-center">

              <p className="agent-hero-kicker text-xs uppercase tracking-[0.25em] text-[var(--gold)]">

                Luminara

              </p>

              <h1 className="agent-hero-title mt-3">What should we do today?</h1>

              <p className="agent-hero-sub mx-auto mt-3 max-w-lg font-body text-sm text-[var(--text-secondary)]">

                Paste a business website, find prospects, write emails, and queue follow-ups —

                in plain English. No settings required to start.

              </p>

              <div className="mt-5 flex flex-wrap justify-center gap-2">

                {QUICK_ACTIONS.map((a) => (

                  <button

                    key={a.id}

                    type="button"

                    className="home-chip"

                    onClick={() => void chat.sendUserMessage(a.prompt)}

                  >

                    {a.label}

                  </button>

                ))}

              </div>

            </div>

          )}



          {hasThread && (

            <div className="agent-thread min-h-0 flex-1 overflow-y-auto pb-4">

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

          )}

        </div>



        <div className="agent-composer-dock shrink-0 px-6 pb-6 pt-2">

          <div className="agent-composer mx-auto w-full max-w-3xl">

            <textarea

              className="agent-composer-input"

              placeholder="Tell me what you need — e.g. Research https://example.com and write outreach for Luminara Digital…"

              rows={hasThread ? 2 : 3}

              value={input}

              onChange={(e) => setInput(e.target.value)}

              onKeyDown={(e) => {

                if (e.key === "Enter" && !e.shiftKey) {

                  e.preventDefault();

                  void sendMessage();

                }

              }}

              autoFocus

            />

            <div className="agent-composer-toolbar">

              <div className="flex flex-wrap gap-2">

                {hasThread &&

                  QUICK_ACTIONS.slice(0, 4).map((a) => (

                    <button

                      key={a.id}

                      type="button"

                      className="agent-toolbar-btn"

                      onClick={() => void chat.sendUserMessage(a.prompt)}

                    >

                      {a.label}

                    </button>

                  ))}

                {onViewConnectors && (

                  <button type="button" className="agent-toolbar-btn" onClick={onViewConnectors}>

                    Connectors

                  </button>

                )}

              </div>

              <button

                type="button"

                className="luminara-copilot-send agent-composer-send"

                disabled={busy || !input.trim()}

                onClick={() => void sendMessage()}

                aria-label="Send message"

              >

                ↑

              </button>

            </div>

          </div>

          {!hasThread && googleConfigured === false && onViewSettings && (

            <p className="mx-auto mt-4 max-w-lg text-center font-body text-xs text-[var(--text-muted)]">

              Optional: connect Gmail in{" "}

              <button type="button" className="text-[var(--gold)] underline" onClick={onViewSettings}>

                Settings

              </button>{" "}

              to send and detect replies automatically.

            </p>

          )}

        </div>

      </div>

    </div>

  );

}


