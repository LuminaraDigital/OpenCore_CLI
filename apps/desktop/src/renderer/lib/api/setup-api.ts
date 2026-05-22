import { apiRequest } from "./client";

export type OllamaProbe = {
  configured_raw?: string;
  base_url: string;
  openai_v1_url: string;
  reachable: boolean;
  openai_v1_ok: boolean;
  models: string[];
  error?: string | null;
  hint?: string | null;
  is_olol_proxy?: boolean;
};

export async function fetchOllamaConfig() {
  return apiRequest<{
    home: string;
    ollama_host: string;
    probe: OllamaProbe;
  }>("/setup/ollama-config");
}

export async function saveOllamaHost(host: string) {
  return apiRequest<{
    success: boolean;
    ollama_host: string;
    probe: OllamaProbe;
    message: string;
  }>("/setup/ollama-host", {
    method: "POST",
    body: JSON.stringify({ host }),
  });
}

export async function probeOllamaHost(host?: string) {
  const q = host ? `?host=${encodeURIComponent(host)}` : "";
  return apiRequest<OllamaProbe>(`/diagnostics/ollama-probe${q}`);
}
