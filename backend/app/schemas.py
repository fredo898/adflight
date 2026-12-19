"""Pydantic v2 OpenAPI schemas with rich examples and descriptions."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


# ---------- Workspace ----------
class WorkspaceOverview(BaseModel):
    workspace_name: str
    ai_credits: int
    plan_name: str
    active_ai_provider: str
    amazon_connection_mode: str
    apify_configured: bool
    mcp_endpoint: str = "/mcp"
    counts: dict[str, int]


# ---------- Ads Library & Apify Pipeline ----------
AdType = Literal[
    "Sponsored Brand",
    "Sponsored Display",
    "Sponsored Products",
    "Sponsored Brands Video",
    "Sponsored Products Video",
]


class ScrapedAdOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    asin: str | None = None
    ad_type: str
    brand_name: str
    headline: str
    subheadline: str
    cta_text: str
    search_keyword: str
    marketplace: str
    placement: str
    image_url: str
    video_url: str | None = None
    landing_url: str | None = None
    rating: float | None = None
    review_count: int | None = None
    price_display: str | None = None
    quality_score: int
    tags: list[str]
    apify_run_id: str | None = None
    created_at: datetime


class ApifyScrapeRequest(BaseModel):
    search_keyword: str = Field(
        ...,
        min_length=2,
        examples=["insulated water bottle"],
        description="Amazon search query to pull Sponsored Brand, Display, and Products ads for.",
    )
    marketplace: Literal["US", "UK", "DE", "CA", "JP"] = "US"
    max_items: int = Field(default=25, ge=1, le=60)
    max_pages: int = Field(default=2, ge=1, le=5)
    use_live_apify: bool | None = Field(
        default=None,
        description="When omitted or true and the live search token is configured, pulls live Amazon SERP results automatically.",
    )


class VideoPullRequest(BaseModel):
    asins: list[str] = Field(
        default_factory=lambda: ["B0D8J2ZB8P", "B0BZYCJK89"],
        description="One or more Amazon ASINs to pull real playable MP4 videos from.",
    )
    search_keyword: str = Field(default="insulated water bottle")
    marketplace: Literal["US", "UK", "DE", "CA", "JP"] = "US"
    max_reviews_scan: int = Field(default=35, ge=5, le=80)


class RawApifyItem(BaseModel):
    """Flexible representation of raw JSON items returned from Amazon search discovery."""

    asin: str | None = None
    title: str | None = None
    headline: str | None = None
    description: str | None = None
    brand: str | None = None
    adType: str | None = None
    isSponsored: bool | None = None
    placement: str | None = None
    positionOnPage: int | None = None
    imageUrl: str | None = None
    imageLarge: str | None = None
    thumbnailImage: str | None = None
    videoUrl: str | None = None
    url: str | None = None
    stars: float | None = None
    reviewsCount: int | None = None
    price: Any = None
    keyword: str | None = None
    searchQuery: str | None = None
    purchaseVolumeText: str | None = None
    amazonChoiceLabel: str | None = None
    badgeText: str | None = None
    isAmazonChoice: bool | None = None
    isBestSeller: bool | None = None


class ApifyIngestRequest(BaseModel):
    search_keyword: str = Field(default="outdoor gear")
    marketplace: str = Field(default="US")
    apify_run_id: str | None = Field(default=None)
    items: list[RawApifyItem]


class ApifyIngestResult(BaseModel):
    run_id: str
    mode: Literal["live_search", "demo_search", "direct_ingest"]
    received_count: int
    cleaned_inserted_count: int
    duplicates_skipped: int
    tokens_spent: int = 0
    remaining_tokens: int | None = None
    ads: list[ScrapedAdOut]


class DatabaseCorpusStats(BaseModel):
    total_ads_indexed: int
    total_videos_indexed: int
    playable_mp4_videos: int
    unique_brands_indexed: int
    same_keyword_peers: int
    peer_brands: list[str]


class DatabasePatternComparison(BaseModel):
    pattern_name: str
    database_benchmark: str
    this_video_status: str
    upgrade_action: str


class ImprovementOpportunity(BaseModel):
    area: str
    gap: str
    action: str


class VideoBeat(BaseModel):
    timestamp: str
    phase: str
    visual_action: str
    caption_or_audio: str
    product_frame_pct: int
    production_method: str = "live_action"
    origin_confidence: str = "inferred"
    camera_spec: str = ""
    lighting_setup: str = ""
    color_grade: str = ""
    transition: str = "Hard Cut"
    remake_method: str = "film_live"
    remake_blueprint: str = ""


class SpVideoFeatureSlot(BaseModel):
    slot_number: int
    feature_focus: str
    canonical_filename: str
    duration_seconds: int
    audio_mode: str
    product_frame_pct: int
    hook_0_3s: str
    compliance_checks: list[str]


class VideoBreakdown(BaseModel):
    is_video_ad: bool
    video_format: str
    duration_seconds: int
    aspect_ratio: str
    audio_behavior: str
    product_frame_coverage_pct: int
    hook_score: int
    production_mix_verdict: str = "100% Live Action (Filmed)"
    production_breakdown: dict[str, int] = Field(default_factory=dict)
    videomd_token_estimate: int = 450
    compliance_flags: list[str]
    timeline_beats: list[VideoBeat]
    sp_multi_video_slots: list[SpVideoFeatureSlot]


class VideoMdExportOut(BaseModel):
    ad_id: str
    brand_name: str
    asin: str | None = None
    filename: str
    token_estimate: int
    production_mix_verdict: str
    production_breakdown: dict[str, int]
    shots_count: int
    video_md: str


# ---------- Brand & Product Reverse-Engineering Playbook ----------
class KeywordClusterItem(BaseModel):
    cluster: str
    keyword: str
    intent: str


class BrandKeywordPreviewRequest(BaseModel):
    brand_name: str = Field(..., min_length=1, examples=["Nike"])
    product_name: str = Field(..., min_length=2, examples=["Running Shoes"])
    extra_keywords: list[str] = Field(default_factory=list)


class BrandPlaybookRequest(BaseModel):
    brand_name: str = Field(..., min_length=1, examples=["Moodclue"])
    product_name: str = Field(..., min_length=2, examples=["Gracie West Dish Cloth"])
    asin: str | None = Field(default=None, examples=["B0YOURASIN"])
    extra_keywords: list[str] = Field(default_factory=list)
    marketplace: Literal["US", "UK", "DE", "CA", "JP"] = "US"
    run_live_scrape: bool = Field(
        default=False,
        description="When true, pulls fresh live Amazon SERP ads & SB Videos for the top expanded keyword(s) before reverse-engineering.",
    )
    max_keywords_to_scrape: int = Field(default=1, ge=1, le=2)


class WinningAdSummary(BaseModel):
    ad_id: str
    asin: str | None = None
    brand_name: str
    ad_type: str
    search_keyword: str
    headline: str
    image_url: str
    video_url: str | None = None
    landing_url: str | None = None
    rating: float | None = None
    review_count: int | None = None
    price_display: str | None = None
    production_mix_verdict: str
    hook_score: int
    top_hook: str
    top_improvement: str


class MasterRemakeShot(BaseModel):
    shot_number: int
    timestamp: str
    phase: str
    production_method: str
    camera_spec: str
    lighting_setup: str
    remake_method: str
    remake_blueprint: str


class CreativeHypothesisOut(BaseModel):
    headline: str
    why_competitors_win: str
    where_we_beat_them: str
    approval_to_amazon_steps: list[str]


class BrandPlaybookOut(BaseModel):
    brand_name: str
    product_name: str
    asin: str | None = None
    marketplace: str
    keyword_clusters: list[KeywordClusterItem]
    scrape_summary: list[dict[str, Any]]
    used_cross_category_fallback: bool
    total_matched_ads: int
    winning_production_mix: str
    production_breakdown: dict[str, int]
    improvement_hypothesis: CreativeHypothesisOut
    winning_ads: list[WinningAdSummary]
    master_shots: list[MasterRemakeShot]
    sp_video_plan: list[SpVideoFeatureSlot]
    brand_assets: list[dict[str, Any]]
    master_video_md: str
    videomd_token_estimate: int
    sb_banner_brief: str
    sb_video_brief: str
    sp_video_brief: str
    reference_ad_ids: list[str]


class AdAnalysisOut(BaseModel):
    ad_id: str
    brand_name: str
    ad_type: str
    search_keyword: str
    marketplace: str
    placement: str
    creative_score: int
    headline_char_count: int
    amazon_compliance_passed: bool
    video_ai_engine: str
    video_ai_model: str
    video_ai_summary: str
    visual_elements_detected: list[str]
    database_corpus: DatabaseCorpusStats
    database_comparisons: list[DatabasePatternComparison]
    why_it_works: list[str]
    improvement_opportunities: list[ImprovementOpportunity]
    video_breakdown: VideoBreakdown
    sb_upgrade_brief: str
    sp_video_brief: str


class AdChatRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=2,
        examples=["Which of our uploaded brand assets should we combine to beat this ad?"],
    )
    asset_ids: list[str] = Field(
        default_factory=list,
        description="Optional subset of Asset Library IDs to reference. Uses full Asset Library when empty.",
    )


class AdChatAssetMatch(BaseModel):
    asset_id: str
    title: str
    asset_type: str
    file_url: str
    why_use: str


class AdChatResponse(BaseModel):
    ad_id: str
    provider_used: str
    answer: str
    matched_assets: list[AdChatAssetMatch]
    recommended_creatives: list[str]
    recommended_format: AdType
    reengineer_brief: str


# ---------- Asset Library ----------
class BrandAssetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    brand_name: str
    asset_type: str
    mime_type: str
    file_url: str
    duration_seconds: int | None = None
    width: int | None = None
    height: int | None = None
    uploaded_by: str
    tags: list[str]
    created_at: datetime


# ---------- AI Studio ----------
class CreativeGenerateRequest(BaseModel):
    prompt: str = Field(
        ...,
        min_length=8,
        examples=[
            "Create a Sponsored Brand ad for an eco-friendly backpack in a rugged outdoor lifestyle setting. Hero product, natural scenery, trustworthy and premium tone."
        ],
    )
    brand_name: str = Field(default="Everleaf Outdoor Gear")
    ad_type: AdType = Field(default="Sponsored Brand")
    reference_ad_ids: list[str] = Field(default_factory=list)
    asset_ids: list[str] = Field(default_factory=list)
    provider: Literal["mock", "gemini", "openai"] | None = None
    num_variants: int = Field(default=2, ge=1, le=4)


class CreativeVariantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    batch_id: str
    variant_label: str
    ad_type: str
    brand_name: str
    headline: str
    body_copy: str
    cta_text: str
    prompt_used: str
    provider: str
    model_name: str
    image_url: str
    video_url: str | None = None
    reference_ad_ids: list[str]
    asset_ids: list[str]
    approval_status: str
    share_token: str
    reviewer_note: str | None = None
    amazon_creative_id: str | None = Field(default=None, validation_alias="datadoe_creative_id")
    credits_spent: int
    created_at: datetime


class CreativeGenerateResponse(BaseModel):
    batch_id: str
    provider_used: str
    credits_spent: int
    remaining_credits: int
    variants: list[CreativeVariantOut]


class CreativeStatusUpdate(BaseModel):
    approval_status: Literal["pending", "approved", "not_approved", "published", "draft", "in_review", "changes_requested"]
    reviewer_note: str | None = None
    reviewer_name: str | None = None


class PublicReviewDecision(BaseModel):
    decision: Literal["approved", "not_approved"]
    reviewer_name: str = Field(default="Brand Reviewer")
    reviewer_note: str | None = None


class KeywordPerformanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    product_name: str
    asin: str
    campaign_id: str
    campaign_name: str
    ad_type: str
    keyword: str
    keyword_cluster: str
    creative_id: str | None = None
    active_creative_theme: str
    impressions: int
    clicks: int
    ctr: float
    conversions: int
    cvr: float
    spend: float
    sales: float
    roas: float


class KeywordMismatchOpportunity(BaseModel):
    product_name: str
    asin: str
    campaign_id: str
    campaign_name: str
    keyword_cluster: str
    keywords: list[str]
    active_creative_theme: str
    cluster_ctr: float
    benchmark_cluster: str
    benchmark_ctr: float
    ctr_gap_pct: float
    cluster_cvr: float
    cluster_roas: float
    recommended_action: str
    suggested_creative_brief: str


class ComplianceCheckRequest(BaseModel):
    ad_type: AdType = Field(default="Sponsored Brand")
    headline: str = Field(..., examples=["Built for the Wild. Made for You."])
    body_copy: str = Field(default="")
    marketplace: Literal["US", "UK", "DE", "CA", "JP"] = "US"
    asin: str | None = Field(default="B0EVR1PACK")
    feature_focus: str | None = Field(
        default=None,
        examples=["Waterproof Recycled Shell Test"],
        description="Single product feature isolated for Sponsored Products Video (1-5 feature videos per ASIN).",
    )
    contains_embedded_text_on_image: bool = False
    contains_synthetic_human: bool = False
    product_frame_coverage_pct: int | None = Field(default=None, ge=0, le=100)


class ComplianceCheckResult(BaseModel):
    ad_type: str
    marketplace: str
    passed: bool
    readiness_score: int
    headline_char_count: int
    headline_char_limit: int
    errors: list[str]
    warnings: list[str]
    pre_flight_checklist: list[str]
    canonical_sp_video_filename: str | None = None


# ---------- Brand & Agency Creative Discussions ----------
class ThreadMessageCreate(BaseModel):
    author_name: str = Field(..., examples=["Maya Lin (Everleaf Brand Lead)"])
    author_role: Literal["brand", "agency", "ai_strategist", "compliance"] = "brand"
    body: str = Field(..., min_length=2)
    pin_x: float | None = Field(default=None, ge=0, le=100)
    pin_y: float | None = Field(default=None, ge=0, le=100)
    pin_label: str | None = Field(default=None, max_length=80)
    decision_tag: Literal["approved", "request_changes", "note", "suggestion"] | None = "note"


class ThreadMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    thread_id: str
    author_name: str
    author_role: str
    body: str
    pin_x: float | None = None
    pin_y: float | None = None
    pin_label: str | None = None
    decision_tag: str | None = None
    created_at: datetime


class CreativeThreadCreate(BaseModel):
    creative_id: str
    title: str = Field(..., min_length=3, examples=["Q4 Sponsored Brand Hero — Headline & Lifestyle Framing"])
    topic: Literal[
        "Creative Direction",
        "Copy & Compliance",
        "Visual Hierarchy",
        "Amazon Policy",
        "Final Sign-Off",
    ] = "Creative Direction"
    brand_stakeholder: str = "Maya Lin (Everleaf Brand Lead)"
    agency_lead: str = "Devon Brooks (Agency Creative Director)"
    initial_message: ThreadMessageCreate | None = None


class CreativeThreadStatusUpdate(BaseModel):
    status: Literal["open", "changes_requested", "approved", "resolved"]


class CreativeThreadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    creative_id: str
    title: str
    topic: str
    status: str
    brand_stakeholder: str
    agency_lead: str
    created_at: datetime
    updated_at: datetime
    messages: list[ThreadMessageOut] = Field(default_factory=list)


# ---------- Split Testing & AI Strategist ----------
class VariantMetrics(BaseModel):
    variant_id: str
    variant_label: str
    headline: str
    body_copy: str
    brand_name: str
    ad_type: str
    image_url: str
    impressions: int
    ctr: float
    cvr: float
    roas: float


class SplitTestOut(BaseModel):
    id: str
    name: str
    campaign_name: str
    datadoe_campaign_id: str
    status: str
    variant_a: VariantMetrics
    variant_b: VariantMetrics
    winner: str
    confidence_level: int
    last_synced_at: datetime


class SplitTestCreate(BaseModel):
    name: str = Field(..., examples=["Everleaf Trail Pack — Studio vs Lifestyle"])
    campaign_name: str = Field(..., examples=["SB | Eco Backpacks | Exact"])
    datadoe_campaign_id: str = Field(default="dd_cmp_custom_01")
    variant_a_id: str
    variant_b_id: str


class StrategistChatRequest(BaseModel):
    split_test_id: str
    question: str = Field(
        ...,
        examples=["Why is Variant B outperforming Variant A, and what should we test next?"],
    )
    provider: Literal["mock", "gemini", "openai"] | None = None


class StrategistChatResponse(BaseModel):
    provider_used: str
    answer: str
    recommended_next_tests: list[str]
    creative_drivers: list[str]


class SbAdNode(BaseModel):
    ad_id: str
    creative_id: str | None = None
    variant_label: str
    headline: str
    ad_format: Literal["PRODUCT_COLLECTION", "BRAND_VIDEO", "STORE_SPOTLIGHT"] = "PRODUCT_COLLECTION"
    custom_image_asset_id: str
    moderation_status: Literal["APPROVED", "PENDING_REVIEW", "REJECTED"] = "APPROVED"
    state: Literal["ENABLED", "PAUSED"] = "ENABLED"
    impressions: int = 0
    ctr: float = 0.0
    cvr: float = 0.0
    roas: float = 0.0


class SbAdGroupNode(BaseModel):
    ad_group_id: str
    name: str
    state: Literal["ENABLED", "PAUSED"] = "ENABLED"
    active_keywords_count: int = 12
    ads: list[SbAdNode] = Field(default_factory=list)


class SbCampaignAuditOut(BaseModel):
    campaign_id: str
    campaign_name: str
    api_version: Literal["v4", "v3_legacy"] = "v4"
    is_v4_split_test_ready: bool = True
    goal: str = "DRIVE_PAGE_VISITS"
    daily_budget: float = 150.0
    ad_groups: list[SbAdGroupNode] = Field(default_factory=list)
    audit_notes: list[str] = Field(default_factory=list)


class SplitTestUploadCreativeRequest(BaseModel):
    creative_id: str
    target_slot: Literal["variant_a", "variant_b"] = "variant_b"
    ad_group_id: str = Field(default="adg_sb_v4_exact_01")
    author_name: str = Field(default="Devon Brooks (Agency)")


class SplitTestUploadCreativeResponse(BaseModel):
    split_test: SplitTestOut
    amazon_ad_id: str
    asset_library_id: str
    moderation_status: str
    push_job_id: str
    message: str


class SplitTestCommentCreate(BaseModel):
    author_name: str = Field(..., examples=["Maya Lin (Everleaf Brand)"])
    author_role: Literal["brand", "agency", "ai_strategist"] = "brand"
    body: str = Field(..., min_length=2)
    action_tag: Literal["note", "scale_winner", "pause_loser", "iterate", "uploaded_variant"] = "note"


class SplitTestCommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    split_test_id: str
    author_name: str
    author_role: str
    body: str
    action_tag: str
    created_at: datetime


# ---------- Amazon Ads Connector (Internal Backend Bridge) ----------
class AmazonPublishRequest(BaseModel):
    creative_id: str
    campaign_id: str = Field(default="cmp_bottle_school_01")
    ad_group_id: str | None = Field(default="adg_school_exact")
    marketplace: Literal["US", "UK", "DE", "CA", "JP"] = "US"
    require_approval: bool = Field(
        default=True,
        description="When true, rejects publishing unless the creative is marked 'approved'.",
    )


class AmazonPushLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    creative_id: str
    campaign_id: str
    ad_group_id: str | None
    marketplace: str
    job_id: str = Field(validation_alias="datadoe_job_id")
    status: str
    is_sandbox: bool = Field(validation_alias="is_mock")
    request_payload: dict[str, Any]
    response_payload: dict[str, Any]
    created_at: datetime


class AmazonConnectionStatusOut(BaseModel):
    mode: str
    provider: str = "datadoe"
    connected: bool
    account_id: str
    capabilities: list[str]
    total_pushes: int
    connected_accounts_count: int = 0
    supports_one_click_connect: bool = True


class AmazonConnectStartRequest(BaseModel):
    brand_name: str = Field(default="Everleaf Outdoor Gear", min_length=2)
    region: Literal["NA", "EU", "FE"] = "NA"
    marketplace: Literal["US", "CA", "UK", "DE", "JP"] = "US"
    provider: Literal["datadoe", "direct"] | None = Field(
        default=None,
        description="Defaults to configured AMAZON_ADS_PROVIDER (datadoe branded approval token or direct LwA).",
    )


class AmazonConnectStartResponse(BaseModel):
    provider: Literal["datadoe", "direct"]
    region: str
    marketplace: str
    state: str
    approval_token: str
    authorization_url: str
    scopes: list[str]
    instructions: str


class AmazonConnectCompleteRequest(BaseModel):
    brand_name: str = Field(default="Everleaf Outdoor Gear", min_length=2)
    region: Literal["NA", "EU", "FE"] = "NA"
    marketplace: Literal["US", "CA", "UK", "DE", "JP"] = "US"
    approval_token: str = Field(..., min_length=6)
    state: str | None = None
    provider: Literal["datadoe", "direct"] | None = None
    account_id: str | None = None
    profile_id: str | None = None
    brand_entity_id: str | None = None


class AmazonAccountConnectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    provider: str
    brand_name: str
    account_id: str
    profile_id: str
    brand_entity_id: str | None = None
    region: str
    marketplace: str
    approval_token: str
    scopes: list[str]
    status: str
    connected_at: datetime
    expires_at: datetime | None = None


# ---------- $1/mo Access + 80%-Margin Token Metering ----------
class UsageRateItemOut(BaseModel):
    key: str
    category: str
    label: str
    tokens: int
    retail_usd: float
    estimated_cogs_usd: float
    net_margin_pct: float
    description: str


class TopUpPackOut(BaseModel):
    pack_id: str
    label: str
    price_usd: float
    tokens: int
    est_stripe_fee_usd: float
    approx_scrapes: int
    approx_15s_videos: int


class UsageLedgerEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    action_type: str
    action_label: str
    tokens_delta: int
    retail_usd: float
    estimated_cogs_usd: float
    stripe_fee_usd: float
    net_margin_pct: float
    reference_id: str | None = None
    created_at: datetime


class BillingSummaryOut(BaseModel):
    plan_name: str
    base_plan_monthly_usd: float
    recommended_annual_usd: float
    stripe_billing_note: str
    token_unit_price_usd: float
    target_gross_margin_pct: float
    remaining_tokens: int
    remaining_value_usd: float
    tokens_charged_only_for: list[str]
    included_free_features: list[str]
    rate_card: list[UsageRateItemOut]
    topup_packs: list[TopUpPackOut]
    realized_usage_retail_usd: float
    realized_usage_cogs_usd: float
    realized_stripe_fees_usd: float
    realized_net_margin_pct: float
    recent_ledger: list[UsageLedgerEntryOut] = Field(default_factory=list)


class TokenTopUpRequest(BaseModel):
    pack_id: Literal["starter_20", "growth_50", "agency_100"] = "growth_50"


class TokenTopUpResponse(BaseModel):
    pack_id: str
    tokens_added: int
    remaining_tokens: int
    ledger_entry: UsageLedgerEntryOut


# Backwards-compatible aliases
DataDoePublishRequest = AmazonPublishRequest
DataDoePushLogOut = AmazonPushLogOut
DataDoeStatusOut = AmazonConnectionStatusOut


# ---------- Project-Centric 6-Stage Campaign Workflow ----------
class ProjectChatTurn(BaseModel):
    role: Literal["user", "advisor"]
    text: str


class CampaignProjectCreate(BaseModel):
    brand_name: str = Field(..., min_length=1, examples=["Nike"])
    product_name: str = Field(..., min_length=2, examples=["Running Shoes"])
    asin: str | None = Field(default=None, examples=["B0NIKE001"])
    marketplace: Literal["US", "UK", "DE", "CA", "JP"] = "US"
    goal: str = Field(
        default="Beat Top SB Video & Launch SP Multi-Video",
        examples=["Lift Top-of-Search CTR with 15s SB Video & 3 SP Feature Clips"],
    )
    brief_notes: str = Field(default="")
    extra_keywords: list[str] = Field(default_factory=list)


class CampaignProjectSummary(BaseModel):
    id: str
    name: str
    brand_name: str
    product_name: str
    asin: str | None = None
    marketplace: str
    goal: str
    target_formats: list[str]
    keywords: list[str]
    current_stage: int
    status: str
    competitor_count: int
    video_count: int
    asset_count: int
    creative_count: int
    approved_count: int
    campaign_id: str
    ad_group_id: str
    updated_at: datetime


class AssetGapItem(BaseModel):
    shot_phase: str
    status: Literal["matched", "missing_gap"]
    detail: str
    recommended_action: str


class ProjectLaunchReadiness(BaseModel):
    ready_to_launch: bool
    approved_creatives_count: int
    pending_creatives_count: int
    compliance_all_passed: bool
    target_campaign_id: str
    target_ad_group_id: str
    checklist: list[str]


class CampaignProjectDetail(BaseModel):
    project: CampaignProjectSummary
    brief_notes: str
    chat_history: list[ProjectChatTurn]
    competitor_ads: list[ScrapedAdOut]
    matched_assets: list[BrandAssetOut]
    asset_gaps: list[AssetGapItem]
    playbook: BrandPlaybookOut
    creatives: list[CreativeVariantOut]
    launch_readiness: ProjectLaunchReadiness


class ProjectChatRequest(BaseModel):
    message: str = Field(..., min_length=2)


class ProjectStageUpdate(BaseModel):
    current_stage: int | None = Field(default=None, ge=1, le=6)
    goal: str | None = None
    keywords: list[str] | None = None
    asset_ids: list[str] | None = None
    brief_notes: str | None = None


class ProjectSubmitHypothesisRequest(BaseModel):
    ad_type: AdType = "Sponsored Brands Video"
    num_variants: int = Field(default=2, ge=1, le=4)


class ProjectLaunchResponse(BaseModel):
    project_id: str
    launched_count: int
    campaign_id: str
    ad_group_id: str
    push_job_ids: list[str]
    status: str
    message: str


class LearnedPatternStat(BaseModel):
    pattern_name: str
    creatives_count: int
    total_sightings: int
    video_count: int
    avg_quality_score: float
    learning_takeaway: str


class ScaleProjectionTier(BaseModel):
    budget_usd: int
    cost_per_1k_usd: float
    actor_mode: str
    total_sponsored_ads: int
    estimated_sb_videos_mp4: int
    estimated_unique_sb_videos: int
    estimated_sb_banners: int
    estimated_sp_product_ads: int
    keywords_covered_2pages: int
    intelligence_unlock: str


class SerpPlacementShare(BaseModel):
    placement_type: str
    share_pct: str
    per_page_yield: str
    fields_captured: str


class GoodVsBadSignal(BaseModel):
    signal_name: str
    weight_pct: int
    how_measured: str
    good_winner_threshold: str
    bad_loser_threshold: str
    unlocked_at_budget: str


class CorpusFlywheelOut(BaseModel):
    storage_engine: str
    is_persistent_postgres: bool
    total_creatives_stored: int
    total_ad_sightings: int
    playable_video_mp4s: int
    unique_brands_indexed: int
    unique_keywords_indexed: int
    why_1000_beats_100_summary: str
    good_vs_bad_signals: list[GoodVsBadSignal]
    learned_patterns: list[LearnedPatternStat]
    serp_placements_captured: list[SerpPlacementShare]
    scale_projections: list[ScaleProjectionTier]
