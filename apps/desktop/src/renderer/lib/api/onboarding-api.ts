import { apiRequest, friendlyError } from "./client";

export type SetupStatusResponse = {
  completion_percent: number;
  checks: Record<string, boolean>;
  home?: string;
};

export type BootstrapResponse = {
  success: boolean;
  home: string;
  created: string[];
  completion_percent: number;
};

export type InstallOllamaResponse = {
  installed: boolean;
  message: string;
};

export type PullModelResponse = {
  success: boolean;
  model?: string;
  requested?: string;
  aliased?: boolean;
  message?: string;
  detail?: unknown;
  error?: string;
};

export type ResolveModelResponse = {
  requested: string;
  resolved: string;
  already_installed: boolean;
};

export type SaveBusinessDnaResponse = {
  profile_id: string;
  name?: string;
};

export type ConnectorStatusItem = {
  connector: string;
  auth_status: string;
  last_sync: string | null;
};

export type OAuthConnectResponse = {
  auth_url?: string;
  state?: string;
  redirect_uri?: string;
  connector?: string;
};

export type WeeklyIntelResponse = {
  report_id?: string;
  profile_id?: string;
  approval_id?: string;
};

export type LatestReportResponse = {
  id: string;
  profile_id: string;
  content_md: string;
  created_at: string;
};

export const onboardingApi = {
  async getSetupStatus(): Promise<SetupStatusResponse> {
    return apiRequest<SetupStatusResponse>("/setup/status");
  },

  async bootstrap(force = false): Promise<BootstrapResponse> {
    return apiRequest<BootstrapResponse>("/setup/bootstrap", {
      method: "POST",
      body: JSON.stringify({ force }),
    });
  },

  async installOllama(): Promise<InstallOllamaResponse> {
    return apiRequest<InstallOllamaResponse>("/setup/install-ollama", {
      method: "POST",
      body: JSON.stringify({}),
    });
  },

  async resolveModel(modelTag: string): Promise<ResolveModelResponse> {
    return apiRequest<ResolveModelResponse>(
      `/setup/resolve-model?model=${encodeURIComponent(modelTag)}`
    );
  },

  async pullModel(modelTag: string): Promise<PullModelResponse> {
    return apiRequest<PullModelResponse>("/setup/pull-model", {
      method: "POST",
      body: JSON.stringify({ model: modelTag }),
    });
  },

  async saveBusinessDna(
    data: Record<string, unknown>,
    profileId?: string
  ): Promise<SaveBusinessDnaResponse> {
    return apiRequest<SaveBusinessDnaResponse>("/business-dna/save", {
      method: "POST",
      body: JSON.stringify({ profile_id: profileId, data }),
    });
  },

  async ingestMemory(profileId: string): Promise<{ chunks_ingested?: number }> {
    return apiRequest(`/business-dna/${profileId}/ingest-memory`, {
      method: "POST",
    });
  },

  async getConnectorStatus(profileId: string): Promise<{
    connectors: ConnectorStatusItem[];
  }> {
    return apiRequest(
      `/connectors/status?profile_id=${encodeURIComponent(profileId)}`
    );
  },

  async connectGa4(profileId: string): Promise<OAuthConnectResponse> {
    return apiRequest("/connectors/ga4/connect", {
      method: "POST",
      body: JSON.stringify({ profile_id: profileId }),
    });
  },

  async connectGoogleAds(profileId: string): Promise<OAuthConnectResponse> {
    return apiRequest("/connectors/google-ads/connect", {
      method: "POST",
      body: JSON.stringify({ profile_id: profileId }),
    });
  },

  async connectGsc(profileId: string): Promise<OAuthConnectResponse> {
    return apiRequest("/connectors/gsc/connect", {
      method: "POST",
      body: JSON.stringify({ profile_id: profileId }),
    });
  },

  async completeOAuthCallback(
    connector: string,
    code: string,
    state: string,
    profileId?: string
  ): Promise<{ success: boolean; error?: string }> {
    const q = new URLSearchParams({ connector, code, state });
    if (profileId) q.set("profile_id", profileId);
    return apiRequest(`/connectors/oauth/callback?${q.toString()}`, {
      method: "POST",
    });
  },

  async connectEmail(
    profileId: string,
    platform: string,
    apiKey?: string
  ): Promise<{ auth_status?: string }> {
    return apiRequest("/connectors/email/connect", {
      method: "POST",
      body: JSON.stringify({ profile_id: profileId, platform, api_key: apiKey }),
    });
  },

  async runWeeklyIntel(profileId?: string): Promise<WeeklyIntelResponse> {
    const q = profileId ? `?profile_id=${encodeURIComponent(profileId)}` : "";
    return apiRequest<WeeklyIntelResponse>(`/intelligence/run-weekly${q}`, {
      method: "POST",
    });
  },

  async getLatestReport(profileId?: string): Promise<LatestReportResponse | null> {
    try {
      const q = profileId ? `?profile_id=${encodeURIComponent(profileId)}` : "";
      return await apiRequest<LatestReportResponse>(
        `/intelligence/latest-report${q}`
      );
    } catch {
      return null;
    }
  },

  recordProgress: async (step: number): Promise<SetupStatusResponse> => {
    try {
      return await onboardingApi.getSetupStatus();
    } catch (err) {
      console.warn(`Step ${step} progress sync failed`, friendlyError(err));
      return { completion_percent: 0, checks: {} };
    }
  },
};

export { friendlyError };
