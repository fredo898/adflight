import type {
  ApifyIngestResult,
  BrandAsset,
  CreativeThread,
  CreativeVariant,
  DataDoePushLog,
  DataDoeStatus,
  ScrapedAd,
  SplitTest,
  StrategistResponse,
  ThreadMessage,
  WorkspaceOverview,
} from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

export function resolveMediaUrl(url: string): string {
  if (!url) return "/demo/everleaf-backpack.jpg";
  if (url.startsWith("/uploads/")) {
    return `${API_BASE}${url}`;
  }
  return url;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!resp.ok) {
    let detail = `Request failed (${resp.status})`;
    try {
      const data = await resp.json();
      detail = data.detail || detail;
    } catch {
      // ignore parse failure
    }
    throw new Error(detail);
  }
  return resp.json();
}

export const api = {
  getWorkspace: () => request<WorkspaceOverview>("/api/v1/workspace"),

  // Ads Library & Apify
  listAds: (adType?: string, q?: string) => {
    const params = new URLSearchParams();
    if (adType && adType !== "All") params.set("ad_type", adType);
    if (q) params.set("q", q);
    const qs = params.toString();
    return request<ScrapedAd[]>(`/api/v1/ads${qs ? `?${qs}` : ""}`);
  },
  runApifyScrape: (payload: {
    search_keyword: string;
    marketplace: string;
    max_items: number;
    use_live_apify: boolean;
  }) =>
    request<ApifyIngestResult>("/api/v1/ads/scrape", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  ingestRawApify: (payload: {
    search_keyword: string;
    marketplace: string;
    items: Record<string, unknown>[];
  }) =>
    request<ApifyIngestResult>("/api/v1/ads/ingest-apify", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Asset Library
  listAssets: () => request<BrandAsset[]>("/api/v1/assets"),
  uploadAsset: (form: FormData) =>
    request<BrandAsset>("/api/v1/assets/upload", {
      method: "POST",
      body: form,
    }),
  deleteAsset: (id: string) =>
    request<{ status: string }>(`/api/v1/assets/${id}`, { method: "DELETE" }),

  // AI Studio
  listCreatives: () => request<CreativeVariant[]>("/api/v1/studio/creatives"),
  generateCreatives: (payload: {
    prompt: string;
    brand_name: string;
    ad_type: string;
    reference_ad_ids: string[];
    asset_ids: string[];
    provider: "mock" | "gemini" | "openai";
    num_variants: number;
  }) =>
    request<{
      batch_id: string;
      provider_used: string;
      credits_spent: number;
      remaining_credits: number;
      variants: CreativeVariant[];
    }>("/api/v1/studio/generate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateCreativeStatus: (creativeId: string, approval_status: string) =>
    request<CreativeVariant>(`/api/v1/studio/creatives/${creativeId}/status`, {
      method: "PATCH",
      body: JSON.stringify({ approval_status }),
    }),

  // Discussions
  listThreads: () => request<CreativeThread[]>("/api/v1/discussions"),
  createThread: (payload: {
    creative_id: string;
    title: string;
    topic: string;
    brand_stakeholder: string;
    agency_lead: string;
    initial_message?: {
      author_name: string;
      author_role: string;
      body: string;
      pin_x?: number;
      pin_y?: number;
      pin_label?: string;
      decision_tag?: string;
    };
  }) =>
    request<CreativeThread>("/api/v1/discussions", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  addThreadMessage: (
    threadId: string,
    payload: {
      author_name: string;
      author_role: string;
      body: string;
      pin_x?: number;
      pin_y?: number;
      pin_label?: string;
      decision_tag?: string;
    }
  ) =>
    request<ThreadMessage>(`/api/v1/discussions/${threadId}/messages`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Split Testing & AI Strategist
  listSplitTests: () => request<SplitTest[]>("/api/v1/split-tests"),
  syncSplitTest: (testId: string) =>
    request<SplitTest>(`/api/v1/split-tests/${testId}/sync-datadoe`, {
      method: "POST",
    }),
  askStrategist: (payload: {
    split_test_id: string;
    question: string;
    provider?: "mock" | "gemini" | "openai";
  }) =>
    request<StrategistResponse>("/api/v1/split-tests/strategist", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // DataDoe Connector
  getDataDoeStatus: () => request<DataDoeStatus>("/api/v1/datadoe/status"),
  listDataDoeLogs: () => request<DataDoePushLog[]>("/api/v1/datadoe/logs"),
  publishToDataDoe: (payload: {
    creative_id: string;
    campaign_id: string;
    ad_group_id?: string;
    marketplace?: string;
    require_approval?: boolean;
  }) =>
    request<DataDoePushLog>("/api/v1/datadoe/publish", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
