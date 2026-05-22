/**
 * Detect local inference backends (Atomic Chat, Ollama) before any install step.
 */

export interface InferenceBackend {
  name: "ollama" | "atomic-chat" | "none";
  url: string;
  modelsAvailable: string[];
  hasLuminaraBrain: boolean;
  version?: string;
}

async function checkEndpoint(
  url: string
): Promise<{ available: boolean; models: string[]; version?: string }> {
  try {
    const response = await fetch(url, { signal: AbortSignal.timeout(3000) });
    if (!response.ok) return { available: false, models: [] };
    const data = (await response.json()) as {
      models?: Array<{ name?: string; id?: string; model?: string }>;
      data?: Array<{ id?: string }>;
    };
    const models =
      data.models?.map((m) => m.name || m.id || m.model || "").filter(Boolean) ??
      data.data?.map((m) => m.id || "").filter(Boolean) ??
      [];
    return { available: true, models };
  } catch {
    return { available: false, models: [] };
  }
}

function hasBrain(models: string[]): boolean {
  return models.some(
    (m) =>
      m.includes("luminara-brain") ||
      m.includes("obliterated") ||
      m.includes("luminara_brain")
  );
}

export async function detectInferenceBackend(): Promise<InferenceBackend> {
  const ollamaHost =
    process.env.OLLAMA_HOST?.replace(/\/$/, "") || "http://127.0.0.1:11434";

  const atomicChat = await checkEndpoint("http://127.0.0.1:1337/v1/models");
  if (atomicChat.available) {
    return {
      name: "atomic-chat",
      url: "http://127.0.0.1:1337/v1",
      modelsAvailable: atomicChat.models,
      hasLuminaraBrain: hasBrain(atomicChat.models),
    };
  }

  const ollama = await checkEndpoint(`${ollamaHost}/api/tags`);
  if (ollama.available) {
    return {
      name: "ollama",
      url: ollamaHost,
      modelsAvailable: ollama.models,
      hasLuminaraBrain: hasBrain(ollama.models),
    };
  }

  return {
    name: "none",
    url: "",
    modelsAvailable: [],
    hasLuminaraBrain: false,
  };
}
