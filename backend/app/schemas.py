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
    datadoe_mode: str
    apify_configured: bool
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
        examples=["eco-friendly hiking backpack"],
        description="Amazon search query to pull Sponsored Brand, Display, and Products ads for.",
    )
    marketplace: Literal["US", "UK", "DE", "CA", "JP"] = "US"
    max_items: int = Field(default=6, ge=1, le=50)
    use_live_apify: bool = Field(
        default=False,
        description="When true and APIFY_API_TOKEN is set, triggers a live Apify actor run; otherwise runs the realistic Apify cleaning simulator.",
    )


class RawApifyItem(BaseModel):
    """Flexible representation of raw JSON items emitted by Apify Amazon scrapers."""

    asin: str | None = None
    title: str | None = None
    headline: str | None = None
    description: str | None = None
    brand: str | None = None
    adType: str | None = None
    isSponsored: bool | None = True
    placement: str | None = None
    imageUrl: str | None = None
    thumbnailImage: str | None = None
    url: str | None = None
    stars: float | None = None
    reviewsCount: int | None = None
    price: Any = None
    keyword: str | None = None


class ApifyIngestRequest(BaseModel):
    search_keyword: str = Field(default="outdoor gear")
    marketplace: str = Field(default="US")
    apify_run_id: str | None = Field(default=None)
    items: list[RawApifyItem]


class ApifyIngestResult(BaseModel):
    run_id: str
    mode: Literal["live_apify", "simulated_apify", "direct_ingest"]
    received_count: int
    cleaned_inserted_count: int
    duplicates_skipped: int
    ads: list[ScrapedAdOut]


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
    reference_ad_ids: list[str]
    asset_ids: list[str]
    approval_status: str
    datadoe_creative_id: str | None = None
    credits_spent: int
    created_at: datetime


class CreativeGenerateResponse(BaseModel):
    batch_id: str
    provider_used: str
    credits_spent: int
    remaining_credits: int
    variants: list[CreativeVariantOut]


class CreativeStatusUpdate(BaseModel):
    approval_status: Literal["draft", "in_review", "changes_requested", "approved", "published"]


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


# ---------- DataDoe Integration ----------
class DataDoePublishRequest(BaseModel):
    creative_id: str
    campaign_id: str = Field(default="dd_cmp_everleaf_sb_01")
    ad_group_id: str | None = Field(default="dd_adg_brand_hero")
    marketplace: Literal["US", "UK", "DE", "CA", "JP"] = "US"
    require_approval: bool = Field(
        default=False,
        description="When true, rejects publishing unless brand/agency approval_status is 'approved'.",
    )


class DataDoePushLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    creative_id: str
    campaign_id: str
    ad_group_id: str | None
    marketplace: str
    datadoe_job_id: str
    status: str
    is_mock: bool
    request_payload: dict[str, Any]
    response_payload: dict[str, Any]
    created_at: datetime


class DataDoeStatusOut(BaseModel):
    mode: str
    api_url: str
    configured: bool
    account_id: str
    delegated_amazon_scopes: list[str]
    total_pushes: int
