import type {
  AdAnalysis,
  AdChatResponse,
  AdSearchIngestResult,
  AmazonAccountConnection,
  AmazonConnectStartResponse,
  AmazonConnectionStatus,
  AmazonPushLog,
  BillingSummary,
  BrandAsset,
  BrandPlaybook,
  CampaignProjectDetail,
  CampaignProjectSummary,
  CorpusFlywheel,
  CreativeThread,
  CreativeVariant,
  KeywordMismatchOpportunity,
  KeywordPerformance,
  McpToolInfo,
  ProjectLaunchResponse,
  ReaFrameForensics,
  SbCampaignAudit,
  ScrapedAd,
  SplitTest,
  SplitTestComment,
  SplitTestUploadCreativeResponse,
  StrategistResponse,
  ThreadMessage,
  UsageLedgerEntry,
  VideoMdExport,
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
  getCorpusFlywheel: () => request<CorpusFlywheel>("/api/v1/ads/corpus-flywheel"),

  // Projects (6-Stage Workflow)
  listProjects: () => request<CampaignProjectSummary[]>("/api/v1/projects"),
  createProject: (payload: {
    brand_name: string;
    product_name: string;
    asin?: string;
    marketplace?: string;
    goal: string;
    brief_notes?: string;
    extra_keywords?: string[];
  }) =>
    request<CampaignProjectDetail>("/api/v1/projects", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getProject: (projectId: string) => request<CampaignProjectDetail>(`/api/v1/projects/${projectId}`),
  chatProjectBrief: (projectId: string, message: string) =>
    request<CampaignProjectDetail>(`/api/v1/projects/${projectId}/chat`, {
      method: "POST",
      body: JSON.stringify({ message }),
    }),
  updateProjectStage: (
    projectId: string,
    payload: {
      current_stage?: number;
      goal?: string;
      keywords?: string[];
      asset_ids?: string[];
      brief_notes?: string;
    }
  ) =>
    request<CampaignProjectDetail>(`/api/v1/projects/${projectId}/stage`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  scanProjectCompetitors: (projectId: string) =>
    request<CampaignProjectDetail>(`/api/v1/projects/${projectId}/scan-competitors`, {
      method: "POST",
    }),
  submitProjectHypothesis: (
    projectId: string,
    payload: { ad_type: string; num_variants?: number }
  ) =>
    request<CampaignProjectDetail>(`/api/v1/projects/${projectId}/submit-hypothesis`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  launchProject: (projectId: string) =>
    request<ProjectLaunchResponse>(`/api/v1/projects/${projectId}/launch`, {
      method: "POST",
    }),

  // Ads Discovery Library
  listAds: (adType?: string, q?: string) => {
    const params = new URLSearchParams();
    if (adType && adType !== "All") params.set("ad_type", adType);
    if (q) params.set("q", q);
    const qs = params.toString();
    return request<ScrapedAd[]>(`/api/v1/ads${qs ? `?${qs}` : ""}`);
  },
  runAdSearch: (payload: {
    search_keyword: string;
    marketplace: string;
    max_items: number;
    max_pages?: number;
    use_live_apify: boolean;
  }) =>
    request<AdSearchIngestResult>("/api/v1/ads/scrape", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  pullLiveVideos: (payload: {
    asins: string[];
    search_keyword: string;
    marketplace: string;
    max_reviews_scan?: number;
  }) =>
    request<AdSearchIngestResult>("/api/v1/ads/pull-videos", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getAdAnalysis: (adId: string) => request<AdAnalysis>(`/api/v1/ads/${adId}/analysis`),
  runVideoAiScan: (adId: string) =>
    request<AdAnalysis>(`/api/v1/ads/${adId}/video-ai-analyze`, { method: "POST" }),
  runReaDecompose: (adId: string) =>
    request<ReaFrameForensics>(`/api/v1/ads/${adId}/rea-decompose`, { method: "POST" }),
  getAdVideoMd: (adId: string) => request<VideoMdExport>(`/api/v1/ads/${adId}/video-md`),
  reverseEngineerBrand: (payload: {
    brand_name: string;
    product_name: string;
    asin?: string;
    extra_keywords?: string[];
    marketplace?: string;
    run_live_scrape?: boolean;
  }) =>
    request<BrandPlaybook>("/api/v1/brands/reverse-engineer", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  chatWithAd: (adId: string, payload: { question: string; asset_ids?: string[] }) =>
    request<AdChatResponse>(`/api/v1/ads/${adId}/chat`, {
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

  // AI Studio & Approvals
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
  updateCreativeStatus: (
    creativeId: string,
    payload: {
      approval_status: "approved" | "not_approved" | "pending";
      reviewer_note?: string;
      reviewer_name?: string;
    }
  ) =>
    request<CreativeVariant>(`/api/v1/studio/creatives/${creativeId}/status`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  // Public Shareable Review Links (for Monday.com / Notion / Slack)
  getPublicReview: (shareToken: string) =>
    request<CreativeVariant>(`/api/v1/review/${shareToken}`),
  submitPublicReviewDecision: (
    shareToken: string,
    payload: {
      decision: "approved" | "not_approved";
      reviewer_name: string;
      reviewer_note?: string;
    }
  ) =>
    request<CreativeVariant>(`/api/v1/review/${shareToken}/decision`, {
      method: "POST",
      body: JSON.stringify(payload),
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

  // Keyword-Creative Performance & Split Testing
  listKeywordPerformance: () => request<KeywordPerformance[]>("/api/v1/performance/keywords"),
  listKeywordMismatches: () =>
    request<KeywordMismatchOpportunity[]>("/api/v1/performance/mismatches"),
  listSplitTests: () => request<SplitTest[]>("/api/v1/split-tests"),
  getSbStructure: () => request<SbCampaignAudit[]>("/api/v1/split-tests/sb-structure"),
  uploadCreativeToSplitTest: (
    testId: string,
    payload: {
      creative_id: string;
      target_slot: "variant_a" | "variant_b";
      ad_group_id?: string;
      author_name?: string;
    }
  ) =>
    request<SplitTestUploadCreativeResponse>(`/api/v1/split-tests/${testId}/upload-creative`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  listSplitTestComments: (testId: string) =>
    request<SplitTestComment[]>(`/api/v1/split-tests/${testId}/comments`),
  addSplitTestComment: (
    testId: string,
    payload: {
      author_name: string;
      author_role: "brand" | "agency" | "ai_strategist";
      body: string;
      action_tag: "note" | "scale_winner" | "pause_loser" | "iterate" | "uploaded_variant";
    }
  ) =>
    request<SplitTestComment>(`/api/v1/split-tests/${testId}/comments`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  syncSplitTest: (testId: string) =>
    request<SplitTest>(`/api/v1/split-tests/${testId}/sync`, {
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

  // Amazon Ads 1-Button Onboarding, Publishing & MCP
  getAmazonStatus: () => request<AmazonConnectionStatus>("/api/v1/amazon/status"),
  listAmazonAccounts: () => request<AmazonAccountConnection[]>("/api/v1/amazon/accounts"),
  startAmazonConnect: (payload: {
    brand_name: string;
    region: "NA" | "EU" | "FE";
    marketplace: "US" | "CA" | "UK" | "DE" | "JP";
    provider?: "datadoe" | "direct";
  }) =>
    request<AmazonConnectStartResponse>("/api/v1/amazon/connect/start", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  completeAmazonConnect: (payload: {
    brand_name: string;
    region: "NA" | "EU" | "FE";
    marketplace: "US" | "CA" | "UK" | "DE" | "JP";
    approval_token: string;
    state?: string;
    provider?: "datadoe" | "direct";
  }) =>
    request<AmazonAccountConnection>("/api/v1/amazon/connect/complete", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  disconnectAmazonAccount: (connectionId: string) =>
    request<{ status: string; id: string }>(`/api/v1/amazon/accounts/${connectionId}`, {
      method: "DELETE",
    }),
  listAmazonLogs: () => request<AmazonPushLog[]>("/api/v1/amazon/logs"),
  publishToAmazon: (payload: {
    creative_id: string;
    campaign_id: string;
    ad_group_id?: string;
    marketplace?: string;
    require_approval?: boolean;
  }) =>
    request<AmazonPushLog>("/api/v1/amazon/publish", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // $1/mo Base Plan & 80%-Margin Usage Billing
  getBillingSummary: () => request<BillingSummary>("/api/v1/billing/summary"),
  topUpTokens: (pack_id: "starter_20" | "growth_50" | "agency_100") =>
    request<{
      pack_id: string;
      tokens_added: number;
      remaining_tokens: number;
      ledger_entry: UsageLedgerEntry;
    }>("/api/v1/billing/topup", {
      method: "POST",
      body: JSON.stringify({ pack_id }),
    }),

  listMcpTools: () =>
    request<{ server: string; endpoint: string; tools: McpToolInfo[] }>("/mcp/tools"),
};
