const API_BASE = "http://127.0.0.1:8742";

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status?: number,
    public readonly userMessage?: string
  ) {
    super(message);
    this.name = "ApiError";
  }
}

const FRIENDLY: Record<number, string> = {
  400: "Something in the form needs a quick fix.",
  404: "We could not find that item. Try going back one step.",
  500: "Luminara hit a snag on your computer. Please try again in a moment.",
  502: "Could not download the AI model. Check Ollama is running and try again.",
  503: "Luminara is still starting up. Give it a few seconds and try again.",
};

function detailFromBody(text: string): string | undefined {
  try {
    const parsed = JSON.parse(text) as { detail?: unknown };
    if (typeof parsed.detail === "string") return parsed.detail;
    if (parsed.detail) return JSON.stringify(parsed.detail);
  } catch {
    if (text.trim()) return text.slice(0, 240);
  }
  return undefined;
}

export function friendlyError(err: unknown): string {
  if (err instanceof ApiError && err.userMessage) return err.userMessage;
  if (err instanceof ApiError && err.status && FRIENDLY[err.status]) {
    return FRIENDLY[err.status];
  }
  if (err instanceof Error && err.message.includes("fetch")) {
    return "Luminara could not reach its local services. Make sure the app is fully open and try again.";
  }
  return "Something went wrong. Please try again or contact support at luminaradigital.io/help.";
}

/** Alias used by some API modules. */
export const apiFetch = apiRequest;

export async function apiRequest<T>(
  path: string,
  init?: RequestInit
): Promise<T> {
  try {
    const res = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers ?? {}),
      },
    });
    if (!res.ok) {
      const text = await res.text().catch(() => "");
      throw new ApiError(
        `${path} ${res.status}: ${text}`,
        res.status,
        detailFromBody(text) ?? FRIENDLY[res.status]
      );
    }
    if (res.status === 204) return undefined as T;
    return (await res.json()) as T;
  } catch (err) {
    if (err instanceof ApiError) throw err;
    throw new ApiError(String(err), undefined, friendlyError(err));
  }
}
