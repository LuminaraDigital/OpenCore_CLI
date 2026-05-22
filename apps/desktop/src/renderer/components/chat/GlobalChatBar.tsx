import { useState } from "react";

type Props = {
  onAsk: (prompt: string) => void;
};

export function GlobalChatBar({ onAsk }: Props) {
  const [input, setInput] = useState("");

  return (
    <div className="global-chat-bar shrink-0 border-t border-[var(--border)] bg-[var(--bg-secondary)] px-4 py-3">
      <form
        className="mx-auto flex max-w-3xl items-center gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          const t = input.trim();
          if (!t) return;
          setInput("");
          onAsk(t);
        }}
      >
        <input
          className="input flex-1 font-body text-sm"
          placeholder="Ask Luminara anything — leads, emails, reports…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
        />
        <button type="submit" className="btn-gold shrink-0 text-sm">
          Ask
        </button>
      </form>
    </div>
  );
}
