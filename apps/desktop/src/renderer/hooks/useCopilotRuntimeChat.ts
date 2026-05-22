import { useCallback, useRef, useState } from "react";

import {
  streamCopilotRun,
  type ChatMessage,
  type ToolCallBlock,
} from "../lib/copilotkit/copilot-stream";
import { checkCopilotBackend } from "../lib/copilotkit/luminara-runtime-adapter";

let idSeq = 0;
function nextId(prefix: string): string {
  idSeq += 1;
  return `${prefix}-${idSeq}`;
}

export function useCopilotRuntimeChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [toolBlocks, setToolBlocks] = useState<ToolCallBlock[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [backendOk, setBackendOk] = useState<boolean | null>(null);
  const historyRef = useRef<Array<{ role: string; content: string }>>([]);
  const threadRef = useRef<string | undefined>(undefined);

  const refreshBackend = useCallback(async () => {
    const ok = await checkCopilotBackend();
    setBackendOk(ok);
    return ok;
  }, []);

  const sendUserMessage = useCallback(
    async (text: string, options?: { demo?: boolean }) => {
      const trimmed = text.trim();
      if (!trimmed || isLoading) return;

      setError(null);
      setToolBlocks([]);
      const userMsg: ChatMessage = {
        id: nextId("u"),
        role: "user",
        content: trimmed,
      };
      setMessages((prev) => [...prev, userMsg]);
      historyRef.current = [...historyRef.current, { role: "user", content: trimmed }];
      setIsLoading(true);

      let assistantId = nextId("a");
      let assistantStarted = false;

      await streamCopilotRun(
        historyRef.current,
        {
          onAssistantStart: (messageId) => {
            assistantId = messageId || assistantId;
            assistantStarted = true;
            setMessages((prev) => [
              ...prev,
              { id: assistantId, role: "assistant", content: "" },
            ]);
          },
          onAssistantDelta: (messageId, delta) => {
            const mid = messageId || assistantId;
            setMessages((prev) => {
              const idx = prev.findIndex((m) => m.id === mid);
              if (idx >= 0) {
                const next = [...prev];
                next[idx] = {
                  ...next[idx],
                  content: next[idx].content + delta,
                };
                return next;
              }
              if (!assistantStarted) {
                assistantStarted = true;
                return [...prev, { id: mid, role: "assistant", content: delta }];
              }
              return prev;
            });
          },
          onAssistantEnd: (messageId) => {
            const mid = messageId || assistantId;
            setMessages((prev) => {
              const msg = prev.find((m) => m.id === mid);
              if (msg?.content) {
                historyRef.current = [
                  ...historyRef.current,
                  { role: "assistant", content: msg.content },
                ];
              }
              return prev;
            });
          },
          onToolCall: (tool) => {
            setToolBlocks((prev) => [...prev, tool]);
          },
          onRunFinished: () => {
            setIsLoading(false);
          },
          onError: (msg) => {
            setError(msg);
            setIsLoading(false);
            if (!assistantStarted) {
              setMessages((prev) => [
                ...prev,
                { id: nextId("a"), role: "assistant", content: msg },
              ]);
            }
          },
        },
        { demo: options?.demo, threadId: threadRef.current }
      );

      setIsLoading(false);
    },
    [isLoading]
  );

  const clearChat = useCallback(() => {
    setMessages([]);
    setToolBlocks([]);
    setError(null);
    historyRef.current = [];
  }, []);

  return {
    messages,
    toolBlocks,
    isLoading,
    error,
    backendOk,
    refreshBackend,
    sendUserMessage,
    clearChat,
  };
}
