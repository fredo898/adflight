export interface WorkspaceOverview {
  workspace_name: string;
  ai_credits: number;
  plan_name: string;
  active_ai_provider: string;
  amazon_connection_mode: string;
  apify_configured: boolean;
  mcp_endpoint: string;
  counts: {
    projects?: number;
    ads: number;
    assets: number;
    creatives: number;
    discussions: number;
    split_tests: number;
    amazon_pushes: number;
    keywords: number;
    connected_accounts?: number;
  };
}

export interface ScrapedAd {
  id: string;
  asin?: string | null;
  ad_type: string;
  brand_name: string;
  headline: string;
  subheadline: string;
  cta_text: string;
  search_keyword: string;
  marketplace: string;
  placement: string;
  image_url: string;
  video_url?: string | null;
  landing_url?: string | null;
  rating?: number | null;
  review_count?: number | null;
  price_display?: string | null;
  quality_score: number;
  tags: string[];
  created_at: string;
}

export interface AdSearchIngestResult {
  run_id: string;
  mode: string;
  received_count: number;
  cleaned_inserted_count: number;
  duplicates_skipped: number;
  tokens_spent?: number;
  remaining_tokens?: number | null;
  ads: ScrapedAd[];
}

export interface DatabaseCorpusStats {
  total_ads_indexed: number;
  total_videos_indexed: number;
  playable_mp4_videos: number;
  unique_brands_indexed: number;
  same_keyword_peers: number;
  peer_brands: string[];
}

export interface DatabasePatternComparison {
  pattern_name: string;
  database_benchmark: string;
  this_video_status: string;
  upgrade_action: string;
}

export interface ImprovementOpportunity {
  area: string;
  gap: string;
  action: string;
}

export interface VideoBeat {
  timestamp: string;
  phase: string;
  visual_action: string;
  caption_or_audio: string;
  product_frame_pct: number;
  production_method?: string;
  origin_confidence?: string;
  camera_spec?: string;
  lighting_setup?: string;
  color_grade?: string;
  transition?: string;
  remake_method?: string;
  remake_blueprint?: string;
}

export interface SpVideoFeatureSlot {
  slot_number: number;
  feature_focus: string;
  canonical_filename: string;
  duration_seconds: number;
  audio_mode: string;
  product_frame_pct: number;
  hook_0_3s: string;
  compliance_checks: string[];
}

export interface VideoBreakdown {
  is_video_ad: boolean;
  video_format: string;
  duration_seconds: number;
  aspect_ratio: string;
  audio_behavior: string;
  product_frame_coverage_pct: number;
  hook_score: number;
  production_mix_verdict?: string;
  production_breakdown?: Record<string, number>;
  videomd_token_estimate?: number;
  compliance_flags: string[];
  timeline_beats: VideoBeat[];
  sp_multi_video_slots: SpVideoFeatureSlot[];
}

export interface VideoMdExport {
  ad_id: string;
  brand_name: string;
  asin?: string | null;
  filename: string;
  token_estimate: number;
  production_mix_verdict: string;
  production_breakdown: Record<string, number>;
  shots_count: number;
  video_md: string;
}

export interface KeywordClusterItem {
  cluster: string;
  keyword: string;
  intent: string;
}

export interface CreativeHypothesis {
  headline: string;
  why_competitors_win: string;
  where_we_beat_them: string;
  approval_to_amazon_steps: string[];
}

export interface WinningAdSummary {
  ad_id: string;
  asin?: string | null;
  brand_name: string;
  ad_type: string;
  search_keyword: string;
  headline: string;
  image_url: string;
  video_url?: string | null;
  landing_url?: string | null;
  rating?: number | null;
  review_count?: number | null;
  price_display?: string | null;
  production_mix_verdict: string;
  hook_score: number;
  top_hook: string;
  top_improvement: string;
}

export interface MasterRemakeShot {
  shot_number: number;
  timestamp: string;
  phase: string;
  production_method: string;
  camera_spec: string;
  lighting_setup: string;
  remake_method: string;
  remake_blueprint: string;
}

export interface BrandPlaybook {
  brand_name: string;
  product_name: string;
  asin?: string | null;
  marketplace: string;
  keyword_clusters: KeywordClusterItem[];
  scrape_summary: Array<Record<string, unknown>>;
  used_cross_category_fallback: boolean;
  total_matched_ads: number;
  winning_production_mix: string;
  production_breakdown: Record<string, number>;
  improvement_hypothesis: CreativeHypothesis;
  winning_ads: WinningAdSummary[];
  master_shots: MasterRemakeShot[];
  sp_video_plan: SpVideoFeatureSlot[];
  brand_assets: Array<{ asset_id: string; title: string; asset_type: string; file_url: string }>;
  master_video_md: string;
  videomd_token_estimate: number;
  sb_banner_brief: string;
  sb_video_brief: string;
  sp_video_brief: string;
  reference_ad_ids: string[];
}

export interface AdAnalysis {
  ad_id: string;
  brand_name: string;
  ad_type: string;
  search_keyword: string;
  marketplace: string;
  placement: string;
  creative_score: number;
  headline_char_count: number;
  amazon_compliance_passed: boolean;
  video_ai_engine: string;
  video_ai_model: string;
  video_ai_summary: string;
  visual_elements_detected: string[];
  database_corpus: DatabaseCorpusStats;
  database_comparisons: DatabasePatternComparison[];
  why_it_works: string[];
  improvement_opportunities: ImprovementOpportunity[];
  video_breakdown: VideoBreakdown;
  sb_upgrade_brief: string;
  sp_video_brief: string;
}

export interface AdChatAssetMatch {
  asset_id: string;
  title: string;
  asset_type: string;
  file_url: string;
  why_use: string;
}

export interface AdChatResponse {
  ad_id: string;
  provider_used: string;
  answer: string;
  matched_assets: AdChatAssetMatch[];
  recommended_creatives: string[];
  recommended_format: "Sponsored Brand" | "Sponsored Brands Video" | "Sponsored Products Video" | string;
  reengineer_brief: string;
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
  video_url?: string | null;
  reference_ad_ids: string[];
  asset_ids: string[];
  approval_status: "pending" | "approved" | "not_approved" | "published" | string;
  share_token: string;
  reviewer_note?: string | null;
  amazon_creative_id?: string | null;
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
  status: string;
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

export interface SbAdNode {
  ad_id: string;
  creative_id?: string | null;
  variant_label: string;
  headline: string;
  ad_format: string;
  custom_image_asset_id: string;
  moderation_status: "APPROVED" | "PENDING_REVIEW" | "REJECTED" | string;
  state: "ENABLED" | "PAUSED" | string;
  impressions: number;
  ctr: number;
  cvr: number;
  roas: number;
}

export interface SbAdGroupNode {
  ad_group_id: string;
  name: string;
  state: string;
  active_keywords_count: number;
  ads: SbAdNode[];
}

export interface SbCampaignAudit {
  campaign_id: string;
  campaign_name: string;
  api_version: "v4" | "v3_legacy" | string;
  is_v4_split_test_ready: boolean;
  goal: string;
  daily_budget: number;
  ad_groups: SbAdGroupNode[];
  audit_notes: string[];
}

export interface SplitTestComment {
  id: string;
  split_test_id: string;
  author_name: string;
  author_role: "brand" | "agency" | "ai_strategist" | string;
  body: string;
  action_tag: "note" | "scale_winner" | "pause_loser" | "iterate" | "uploaded_variant" | string;
  created_at: string;
}

export interface SplitTestUploadCreativeResponse {
  split_test: SplitTest;
  amazon_ad_id: string;
  asset_library_id: string;
  moderation_status: string;
  push_job_id: string;
  message: string;
}

export interface KeywordPerformance {
  id: string;
  product_name: string;
  asin: string;
  campaign_id: string;
  campaign_name: string;
  ad_type: string;
  keyword: string;
  keyword_cluster: string;
  creative_id?: string | null;
  active_creative_theme: string;
  impressions: number;
  clicks: number;
  ctr: number;
  conversions: number;
  cvr: number;
  spend: number;
  sales: number;
  roas: number;
}

export interface KeywordMismatchOpportunity {
  product_name: string;
  asin: string;
  campaign_id: string;
  campaign_name: string;
  keyword_cluster: string;
  keywords: string[];
  active_creative_theme: string;
  cluster_ctr: number;
  benchmark_cluster: string;
  benchmark_ctr: number;
  ctr_gap_pct: number;
  cluster_cvr: number;
  cluster_roas: number;
  recommended_action: string;
  suggested_creative_brief: string;
}

export interface AmazonConnectionStatus {
  mode: string;
  provider?: string;
  connected: boolean;
  account_id: string;
  capabilities: string[];
  total_pushes: number;
  connected_accounts_count?: number;
  supports_one_click_connect?: boolean;
}

export interface AmazonConnectStartResponse {
  provider: "datadoe" | "direct";
  region: string;
  marketplace: string;
  state: string;
  approval_token: string;
  authorization_url: string;
  scopes: string[];
  instructions: string;
}

export interface AmazonAccountConnection {
  id: string;
  provider: string;
  brand_name: string;
  account_id: string;
  profile_id: string;
  brand_entity_id?: string | null;
  region: string;
  marketplace: string;
  approval_token: string;
  scopes: string[];
  status: string;
  connected_at: string;
  expires_at?: string | null;
}

export interface UsageRateItem {
  key: string;
  category: "scraping" | "video_asset" | "included_free" | string;
  label: string;
  tokens: number;
  retail_usd: number;
  estimated_cogs_usd: number;
  net_margin_pct: number;
  description: string;
}

export interface TopUpPack {
  pack_id: "starter_20" | "growth_50" | "agency_100" | string;
  label: string;
  price_usd: number;
  tokens: number;
  est_stripe_fee_usd: number;
  approx_scrapes: number;
  approx_15s_videos: number;
}

export interface UsageLedgerEntry {
  id: string;
  action_type: string;
  action_label: string;
  tokens_delta: number;
  retail_usd: number;
  estimated_cogs_usd: number;
  stripe_fee_usd: number;
  net_margin_pct: number;
  reference_id?: string | null;
  created_at: string;
}

export interface BillingSummary {
  plan_name: string;
  base_plan_monthly_usd: number;
  recommended_annual_usd: number;
  stripe_billing_note: string;
  token_unit_price_usd: number;
  target_gross_margin_pct: number;
  remaining_tokens: number;
  remaining_value_usd: number;
  tokens_charged_only_for: string[];
  included_free_features: string[];
  rate_card: UsageRateItem[];
  topup_packs: TopUpPack[];
  realized_usage_retail_usd: number;
  realized_usage_cogs_usd: number;
  realized_stripe_fees_usd: number;
  realized_net_margin_pct: number;
  recent_ledger: UsageLedgerEntry[];
}

export interface AmazonPushLog {
  id: string;
  creative_id: string;
  campaign_id: string;
  ad_group_id?: string | null;
  marketplace: string;
  job_id: string;
  status: string;
  is_sandbox: boolean;
  request_payload: Record<string, unknown>;
  response_payload: Record<string, unknown>;
  created_at: string;
}

export interface McpToolInfo {
  name: string;
  description: string;
}

export type ActiveTab =
  | "projects"
  | "overview"
  | "ads"
  | "assets"
  | "studio"
  | "discussions"
  | "split-tests"
  | "billing"
  | "api";

export interface ProjectChatTurn {
  role: "user" | "advisor";
  text: string;
}

export interface CampaignProjectSummary {
  id: string;
  name: string;
  brand_name: string;
  product_name: string;
  asin?: string | null;
  marketplace: string;
  goal: string;
  target_formats: string[];
  keywords: string[];
  current_stage: number;
  status: string;
  competitor_count: number;
  video_count: number;
  asset_count: number;
  creative_count: number;
  approved_count: number;
  campaign_id: string;
  ad_group_id: string;
  updated_at: string;
}

export interface AssetGapItem {
  shot_phase: string;
  status: "matched" | "missing_gap";
  detail: string;
  recommended_action: string;
}

export interface ProjectLaunchReadiness {
  ready_to_launch: boolean;
  approved_creatives_count: number;
  pending_creatives_count: number;
  compliance_all_passed: boolean;
  target_campaign_id: string;
  target_ad_group_id: string;
  checklist: string[];
}

export interface CampaignProjectDetail {
  project: CampaignProjectSummary;
  brief_notes: string;
  chat_history: ProjectChatTurn[];
  competitor_ads: ScrapedAd[];
  matched_assets: BrandAsset[];
  asset_gaps: AssetGapItem[];
  playbook: BrandPlaybook;
  creatives: CreativeVariant[];
  launch_readiness: ProjectLaunchReadiness;
}

export interface ProjectLaunchResponse {
  project_id: string;
  launched_count: number;
  campaign_id: string;
  ad_group_id: string;
  push_job_ids: string[];
  status: string;
  message: string;
}

export interface LearnedPatternStat {
  pattern_name: string;
  creatives_count: number;
  total_sightings: number;
  video_count: number;
  avg_quality_score: number;
  learning_takeaway: string;
}

export interface SerpPlacementShare {
  placement_type: string;
  share_pct: string;
  per_page_yield: string;
  fields_captured: string;
}

export interface ScaleProjectionTier {
  budget_usd: number;
  cost_per_1k_usd: number;
  actor_mode: string;
  total_sponsored_ads: number;
  estimated_sb_videos_mp4: number;
  estimated_unique_sb_videos: number;
  estimated_sb_banners: number;
  estimated_sp_product_ads: number;
  keywords_covered_2pages: number;
  intelligence_unlock: string;
}

export interface GoodVsBadSignal {
  signal_name: string;
  weight_pct: number;
  how_measured: string;
  good_winner_threshold: string;
  bad_loser_threshold: string;
  unlocked_at_budget: string;
}

export interface CorpusFlywheel {
  storage_engine: string;
  is_persistent_postgres: boolean;
  total_creatives_stored: number;
  total_ad_sightings: number;
  playable_video_mp4s: number;
  unique_brands_indexed: number;
  unique_keywords_indexed: number;
  why_1000_beats_100_summary: string;
  good_vs_bad_signals: GoodVsBadSignal[];
  learned_patterns: LearnedPatternStat[];
  serp_placements_captured: SerpPlacementShare[];
  scale_projections: ScaleProjectionTier[];
}

export interface ReaShotForensic {
  shot_index: number;
  start_s: number;
  end_s: number;
  duration_s: number;
  start_frame: number;
  end_frame: number;
  transition_in: string;
  boundary_score: number;
  camera_motion: string;
  optical_flow_px: number;
  production_method: string;
  flat_block_ratio: number;
  palette95_colors: number;
  noise_sigma: number;
  sat_p90: number;
  luma_mean: number;
  contrast_stops: number;
  color_temperature: string;
  lighting_setup: string;
}

export interface ReaFrameForensics {
  ad_id: string;
  brand_name: string;
  asin?: string | null;
  search_keyword: string;
  video_url: string;
  engine: string;
  width: number;
  height: number;
  fps: number;
  total_frames: number;
  duration_s: number;
  shots_count: number;
  avg_shot_duration_s: number;
  cuts_per_minute: number;
  production_mix_verdict: string;
  exploitable_weaknesses: string[];
  gemini_omni_remake_prompt: string;
  shots: ReaShotForensic[];
}
