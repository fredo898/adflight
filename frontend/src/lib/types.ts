export interface WorkspaceOverview {
  workspace_name: string;
  ai_credits: number;
  plan_name: string;
  active_ai_provider: string;
  datadoe_mode: string;
  apify_configured: boolean;
  counts: {
    ads: number;
    assets: number;
    creatives: number;
    discussions: number;
    split_tests: number;
    datadoe_pushes: number;
  };
}

export interface ScrapedAd {
  id: string;
  asin?: string | null;
  ad_type: "Sponsored Brand" | "Sponsored Display" | "Sponsored Products" | string;
  brand_name: string;
  headline: string;
  subheadline: string;
  cta_text: string;
  search_keyword: string;
  marketplace: string;
  placement: string;
  image_url: string;
  landing_url?: string | null;
  rating?: number | null;
  review_count?: number | null;
  price_display?: string | null;
  quality_score: number;
  tags: string[];
  apify_run_id?: string | null;
  created_at: string;
}

export interface ApifyIngestResult {
  run_id: string;
  mode: "live_apify" | "simulated_apify" | "direct_ingest";
  received_count: number;
  cleaned_inserted_count: number;
  duplicates_skipped: number;
  ads: ScrapedAd[];
}

export interface BrandAsset {
  id: string;
  title: string;
  brand_name: string;
  asset_type: string;
  mime_type: string;
  file_url: string;
  duration_seconds?: number | null;
  width?: number | null;
  height?: number | null;
  uploaded_by: string;
  tags: string[];
  created_at: string;
}

export interface CreativeVariant {
  id: string;
  batch_id: string;
  variant_label: string;
  ad_type: string;
  brand_name: string;
  headline: string;
  body_copy: string;
  cta_text: string;
  prompt_used: string;
  provider: string;
  model_name: string;
  image_url: string;
  reference_ad_ids: string[];
  asset_ids: string[];
  approval_status: "draft" | "in_review" | "changes_requested" | "approved" | "published" | string;
  datadoe_creative_id?: string | null;
  credits_spent: number;
  created_at: string;
}

export interface ThreadMessage {
  id: string;
  thread_id: string;
  author_name: string;
  author_role: "brand" | "agency" | "ai_strategist" | "compliance" | string;
  body: string;
  pin_x?: number | null;
  pin_y?: number | null;
  pin_label?: string | null;
  decision_tag?: "approved" | "request_changes" | "note" | "suggestion" | string | null;
  created_at: string;
}

export interface CreativeThread {
  id: string;
  creative_id: string;
  title: string;
  topic: string;
  status: "open" | "changes_requested" | "approved" | "resolved" | string;
  brand_stakeholder: string;
  agency_lead: string;
  created_at: string;
  updated_at: string;
  messages: ThreadMessage[];
}

export interface VariantMetrics {
  variant_id: string;
  variant_label: string;
  headline: string;
  body_copy: string;
  brand_name: string;
  ad_type: string;
  image_url: string;
  impressions: number;
  ctr: number;
  cvr: number;
  roas: number;
}

export interface SplitTest {
  id: string;
  name: string;
  campaign_name: string;
  datadoe_campaign_id: string;
  status: string;
  variant_a: VariantMetrics;
  variant_b: VariantMetrics;
  winner: string;
  confidence_level: number;
  last_synced_at: string;
}

export interface StrategistResponse {
  provider_used: string;
  answer: string;
  recommended_next_tests: string[];
  creative_drivers: string[];
}

export interface DataDoeStatus {
  mode: string;
  api_url: string;
  configured: boolean;
  account_id: string;
  delegated_amazon_scopes: string[];
  total_pushes: number;
}

export interface DataDoePushLog {
  id: string;
  creative_id: string;
  campaign_id: string;
  ad_group_id?: string | null;
  marketplace: string;
  datadoe_job_id: string;
  status: string;
  is_mock: boolean;
  request_payload: Record<string, unknown>;
  response_payload: Record<string, unknown>;
  created_at: string;
}

export type ActiveTab =
  | "overview"
  | "ads"
  | "assets"
  | "studio"
  | "discussions"
  | "split-tests"
  | "api";
