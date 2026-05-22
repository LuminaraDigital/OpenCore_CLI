/**
 * Dev fallback when @copilotkit/react-core is not installed (npm EPERM on Windows).
 * Replace with real package: npm install @copilotkit/react-core@^1.57.2
 */
import type { ReactNode } from "react";

export function CopilotKit({
  children,
}: {
  children?: ReactNode;
  runtimeUrl?: string;
  agent?: string;
  showDevConsole?: boolean;
}) {
  return <>{children}</>;
}

export function useCoAgent<T>(_opts: { name: string; initialState: T }) {
  return { state: _opts.initialState, setState: () => undefined };
}

export function useCopilotAction(_opts: unknown) {
  return undefined;
}

export function useCopilotChat() {
  return {
    visibleMessages: [] as Array<{ id: string; role: string; content: string }>,
    appendMessage: async () => undefined,
    isLoading: false,
  };
}
