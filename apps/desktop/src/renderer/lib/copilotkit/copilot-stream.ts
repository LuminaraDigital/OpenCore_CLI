/**
 * AG-UI SSE client for Luminara's /copilotkit endpoint (works without @copilotkit/react-core).
 */

import {
  LUMINARA_COPILOT_RUNTIME_URL,
  resolveRuntimeUrl,
} from "./luminara-runtime-adapter";

export type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
};

export type ToolCallBlock = {
  id: string;
  name: string;
  args: Record<string, unknown>;
};

export type StreamCallbacks = {
  onAssistantStart?: (messageId: string) => void;
  onAssistantDelta?: (messageId: string, delta: string) => void;
  onAssistantEnd?: (messageId: string) => void;
  onToolCall?: (tool: ToolCallBlock) => void;
  onRunFinished?: () => void;
  onError?: (message: string) => void;
};

function parseSseLine(line: string): { type: string; [key: string]: unknown } | null {
  const trimmed = line.trim();
  if (!trimmed.startsWith("data:")) return null;
  try {
    return JSON.parse(trimmed.slice(5).trim()) as { type: string; [key: string]: unknown };
  } catch {
    return null;
  }
}

export async function streamCopilotRun(
  messages: Array<{ role: string; content: string }>,
  callbacks: StreamCallbacks,
  options?: { demo?: boolean; threadId?: string }
): Promise<void> {
  const url = options?.demo ? `${LUMINARA_COPILOT_RUNTIME_URL}?demo=1` : resolveRuntimeUrl();

  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    signal: AbortSignal.timeout(120_000),
    body: JSON.stringify({
      messages,
      threadId: options?.threadId,
      demo: options?.demo,
    }),
  });

  if (!res.ok) {
    callbacks.onError?.(`Agent unavailable (${res.status}). Check that Luminara backend is running.`);
    return;
  }

  const reader = res.body?.getReader();
  if (!reader) {
    callbacks.onError?.("No response stream from agent.");
    return;
  }

  const decoder = new TextDecoder();
  let buffer = "";
  const toolArgs: Record<string, string> = {};
  const toolNames: Record<string, string> = {};

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split("\n\n");
      buffer = parts.pop() ?? "";

      for (const block of parts) {
        for (const line of block.split("\n")) {
          const evt = parseSseLine(line);
          if (!evt?.type) continue;

          switch (evt.type) {
            case "TEXT_MESSAGE_START":
              callbacks.onAssistantStart?.(String(evt.messageId ?? ""));
              break;
            case "TEXT_MESSAGE_CONTENT":
              callbacks.onAssistantDelta?.(
                String(evt.messageId ?? ""),
                String(evt.delta ?? "")
              );
              break;
            case "TEXT_MESSAGE_END":
              callbacks.onAssistantEnd?.(String(evt.messageId ?? ""));
              break;
            case "TOOL_CALL_START": {
              const id = String(evt.toolCallId ?? "");
              toolArgs[id] = "";
              toolNames[id] = String(evt.toolCallName ?? "unknown");
              break;
            }
            case "TOOL_CALL_ARGS": {
              const id = String(evt.toolCallId ?? "");
              toolArgs[id] = (toolArgs[id] ?? "") + String(evt.delta ?? "");
              break;
            }
            case "TOOL_CALL_END": {
              const id = String(evt.toolCallId ?? "");
              let args: Record<string, unknown> = {};
              try {
                args = JSON.parse(toolArgs[id] || "{}") as Record<string, unknown>;
              } catch {
                args = {};
              }
              delete toolArgs[id];
              const name = toolNames[id] ?? "unknown";
              delete toolNames[id];
              callbacks.onToolCall?.({ id, name, args });
              break;
            }
            case "RUN_FINISHED":
              callbacks.onRunFinished?.();
              break;
            default:
              break;
          }
        }
      }
    }
  } catch (err) {
    callbacks.onError?.(err instanceof Error ? err.message : "Connection lost");
  } finally {
    reader.releaseLock();
  }
}
