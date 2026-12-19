"""SQLAlchemy ORM models for AdFlight."""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _uuid() -> str:
    return str(uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class WorkspaceState(Base):
    """Tracks usage token balance ($1/mo base plan), workspace name, and active integrations."""

    __tablename__ = "workspace_state"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    workspace_name: Mapped[str] = mapped_column(String(120), default="Everleaf Studio")
    ai_credits: Mapped[int] = mapped_column(Integer, default=2450)
    plan_name: Mapped[str] = mapped_column(String(64), default="$1/mo Access + Usage")
    base_plan_monthly_usd: Mapped[float] = mapped_column(Float, default=1.00)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)


class UsageLedgerEntry(Base):
    """Transparent usage ledger enforcing 80% net gross margin on Scraping & Video Assets only."""

    __tablename__ = "usage_ledger"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    action_type: Mapped[str] = mapped_column(
        String(48), index=True
    )  # scraping | video_asset | topup | included_free
    action_label: Mapped[str] = mapped_column(String(180))
    tokens_delta: Mapped[int] = mapped_column(Integer)  # negative for spend, positive for topup, 0 for included
    retail_usd: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_cogs_usd: Mapped[float] = mapped_column(Float, default=0.0)
    stripe_fee_usd: Mapped[float] = mapped_column(Float, default=0.0)
    net_margin_pct: Mapped[float] = mapped_column(Float, default=80.0)
    reference_id: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class AmazonAccountConnection(Base):
    """Connected Amazon Ads advertiser/agency account onboarded via 1-button DataDoe or LwA flow."""

    __tablename__ = "amazon_account_connections"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    provider: Mapped[str] = mapped_column(String(32), default="datadoe")  # datadoe | direct
    brand_name: Mapped[str] = mapped_column(String(140))
    account_id: Mapped[str] = mapped_column(String(120), index=True)
    profile_id: Mapped[str] = mapped_column(String(80))
    brand_entity_id: Mapped[str | None] = mapped_column(String(80))
    region: Mapped[str] = mapped_column(String(8), default="NA")  # NA | EU | FE
    marketplace: Mapped[str] = mapped_column(String(16), default="US")
    approval_token: Mapped[str] = mapped_column(String(160))
    scopes: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(32), default="connected")  # pending | connected | expiring_soon | revoked
    connected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ScrapedAd(Base):
    """Cleaned, deduplicated Amazon Sponsored Ad record ingested via Apify."""

    __tablename__ = "scraped_ads"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    dedup_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    asin: Mapped[str | None] = mapped_column(String(20), index=True)
    ad_type: Mapped[str] = mapped_column(String(40), index=True)  # Sponsored Brand | Sponsored Display | Sponsored Products
    brand_name: Mapped[str] = mapped_column(String(120), index=True)
    headline: Mapped[str] = mapped_column(String(280))
    subheadline: Mapped[str] = mapped_column(Text, default="")
    cta_text: Mapped[str] = mapped_column(String(80), default="Shop Now")
    search_keyword: Mapped[str] = mapped_column(String(160), index=True)
    marketplace: Mapped[str] = mapped_column(String(16), default="US")
    placement: Mapped[str] = mapped_column(String(64), default="Top of Search")
    image_url: Mapped[str] = mapped_column(String(500))
    video_url: Mapped[str | None] = mapped_column(String(600))
    landing_url: Mapped[str | None] = mapped_column(String(500))
    rating: Mapped[float | None] = mapped_column(Float)
    review_count: Mapped[int | None] = mapped_column(Integer)
    price_display: Mapped[str | None] = mapped_column(String(40))
    quality_score: Mapped[int] = mapped_column(Integer, default=85)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    apify_run_id: Mapped[str | None] = mapped_column(String(80))
    raw_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    sighting_count: Mapped[int] = mapped_column(Integer, default=1)
    learned_hook_pattern: Mapped[str] = mapped_column(String(80), default="0-3s Visual Proof Hook")
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class BrandAsset(Base):
    """Brand or agency uploaded product photo, lifestyle image, logo, or video."""

    __tablename__ = "brand_assets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    title: Mapped[str] = mapped_column(String(160))
    brand_name: Mapped[str] = mapped_column(String(120), default="Everleaf Outdoor Gear")
    asset_type: Mapped[str] = mapped_column(String(40))  # Product Photo | Lifestyle | Video | Brand Logo
    mime_type: Mapped[str] = mapped_column(String(80), default="image/jpeg")
    file_url: Mapped[str] = mapped_column(String(500))
    duration_seconds: Mapped[int | None] = mapped_column(Integer)
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    uploaded_by: Mapped[str] = mapped_column(String(120), default="Agency Creative Team")
    tags: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class CreativeVariant(Base):
    """AI-generated ad creative candidate ready for review, split-testing, or DataDoe upload."""

    __tablename__ = "creative_variants"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    batch_id: Mapped[str] = mapped_column(String(36), index=True)
    variant_label: Mapped[str] = mapped_column(String(40), default="Variant A")
    ad_type: Mapped[str] = mapped_column(String(40), default="Sponsored Brand")
    brand_name: Mapped[str] = mapped_column(String(120), default="Everleaf Outdoor Gear")
    headline: Mapped[str] = mapped_column(String(200))
    body_copy: Mapped[str] = mapped_column(Text)
    cta_text: Mapped[str] = mapped_column(String(60), default="Shop Now")
    prompt_used: Mapped[str] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(String(32), default="mock")
    model_name: Mapped[str] = mapped_column(String(80), default="adflight-mock-studio-v1")
    image_url: Mapped[str] = mapped_column(String(500))
    video_url: Mapped[str | None] = mapped_column(String(600))
    reference_ad_ids: Mapped[list] = mapped_column(JSON, default=list)
    asset_ids: Mapped[list] = mapped_column(JSON, default=list)
    approval_status: Mapped[str] = mapped_column(
        String(32), default="pending"
    )  # pending | approved | not_approved | published
    share_token: Mapped[str] = mapped_column(String(32), unique=True, index=True, default=lambda: uuid4().hex[:12])
    reviewer_note: Mapped[str | None] = mapped_column(Text)
    datadoe_creative_id: Mapped[str | None] = mapped_column(String(120))
    credits_spent: Mapped[int] = mapped_column(Integer, default=25)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    threads: Mapped[list["CreativeThread"]] = relationship(
        back_populates="creative", cascade="all, delete-orphan"
    )


class CreativeThread(Base):
    """In-depth collaborative creative discussion between brands and agencies."""

    __tablename__ = "creative_threads"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    creative_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("creative_variants.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(200))
    topic: Mapped[str] = mapped_column(
        String(64), default="Creative Direction"
    )  # Creative Direction | Copy & Compliance | Visual Hierarchy | Amazon Policy | Final Sign-Off
    status: Mapped[str] = mapped_column(
        String(32), default="open"
    )  # open | changes_requested | approved | resolved
    brand_stakeholder: Mapped[str] = mapped_column(String(120), default="Maya Lin (Everleaf Brand Lead)")
    agency_lead: Mapped[str] = mapped_column(String(120), default="Devon Brooks (Agency Creative Director)")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    creative: Mapped["CreativeVariant"] = relationship(back_populates="threads")
    messages: Mapped[list["ThreadMessage"]] = relationship(
        back_populates="thread",
        cascade="all, delete-orphan",
        order_by="ThreadMessage.created_at",
    )


class ThreadMessage(Base):
    """Individual comment or pinned visual annotation inside a CreativeThread."""

    __tablename__ = "thread_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    thread_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("creative_threads.id", ondelete="CASCADE"), index=True
    )
    author_name: Mapped[str] = mapped_column(String(120))
    author_role: Mapped[str] = mapped_column(
        String(32)
    )  # brand | agency | ai_strategist | compliance
    body: Mapped[str] = mapped_column(Text)
    pin_x: Mapped[float | None] = mapped_column(Float)  # 0..100% coordinate on creative preview
    pin_y: Mapped[float | None] = mapped_column(Float)  # 0..100% coordinate on creative preview
    pin_label: Mapped[str | None] = mapped_column(String(80))
    decision_tag: Mapped[str | None] = mapped_column(
        String(40)
    )  # approved | request_changes | note | suggestion
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    thread: Mapped["CreativeThread"] = relationship(back_populates="messages")


class SplitTest(Base):
    """A/B creative experiment comparing two variants synced from DataDoe."""

    __tablename__ = "split_tests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(180))
    campaign_name: Mapped[str] = mapped_column(String(180))
    datadoe_campaign_id: Mapped[str] = mapped_column(String(120), default="dd_cmp_everleaf_sb_01")
    status: Mapped[str] = mapped_column(String(32), default="active")  # draft | active | completed
    variant_a_id: Mapped[str] = mapped_column(String(36), ForeignKey("creative_variants.id"))
    variant_b_id: Mapped[str] = mapped_column(String(36), ForeignKey("creative_variants.id"))

    # Variant A telemetry (synced via DataDoe)
    a_impressions: Mapped[int] = mapped_column(Integer, default=42800)
    a_ctr: Mapped[float] = mapped_column(Float, default=0.42)
    a_cvr: Mapped[float] = mapped_column(Float, default=12.1)
    a_roas: Mapped[float] = mapped_column(Float, default=4.32)

    # Variant B telemetry (synced via DataDoe)
    b_impressions: Mapped[int] = mapped_column(Integer, default=43950)
    b_ctr: Mapped[float] = mapped_column(Float, default=0.58)
    b_cvr: Mapped[float] = mapped_column(Float, default=15.7)
    b_roas: Mapped[float] = mapped_column(Float, default=6.18)

    winner: Mapped[str] = mapped_column(String(16), default="variant_b")  # variant_a | variant_b | inconclusive
    confidence_level: Mapped[int] = mapped_column(Integer, default=95)
    last_synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    comments: Mapped[list["SplitTestComment"]] = relationship(
        back_populates="split_test",
        cascade="all, delete-orphan",
        order_by="SplitTestComment.created_at",
    )


class SplitTestComment(Base):
    """In-test collaborative discussion message anchored to a Sponsored Brands split test."""

    __tablename__ = "split_test_comments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    split_test_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("split_tests.id", ondelete="CASCADE"), index=True
    )
    author_name: Mapped[str] = mapped_column(String(120))
    author_role: Mapped[str] = mapped_column(String(32), default="brand")  # brand | agency | ai_strategist
    body: Mapped[str] = mapped_column(Text)
    action_tag: Mapped[str] = mapped_column(
        String(40), default="note"
    )  # note | scale_winner | pause_loser | iterate | uploaded_variant
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    split_test: Mapped["SplitTest"] = relationship(back_populates="comments")


class CampaignProject(Base):
    """Self-contained Brand + Product campaign project carrying a goal through 6 stages."""

    __tablename__ = "campaign_projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(200))
    brand_name: Mapped[str] = mapped_column(String(120), index=True)
    product_name: Mapped[str] = mapped_column(String(180))
    asin: Mapped[str | None] = mapped_column(String(20))
    marketplace: Mapped[str] = mapped_column(String(16), default="US")
    goal: Mapped[str] = mapped_column(String(180), default="Beat Top SB Video & Launch SP Multi-Video")
    target_formats: Mapped[list] = mapped_column(
        JSON, default=lambda: ["Sponsored Brands Video", "Sponsored Products Video", "Sponsored Brand"]
    )
    keywords: Mapped[list] = mapped_column(JSON, default=list)
    brief_notes: Mapped[str] = mapped_column(Text, default="")
    chat_history: Mapped[list] = mapped_column(JSON, default=list)
    current_stage: Mapped[int] = mapped_column(Integer, default=1)  # 1..6
    status: Mapped[str] = mapped_column(String(32), default="setup")
    asset_ids: Mapped[list] = mapped_column(JSON, default=list)
    creative_ids: Mapped[list] = mapped_column(JSON, default=list)
    campaign_id: Mapped[str] = mapped_column(String(120), default="cmp_sbv4_project_01")
    ad_group_id: Mapped[str] = mapped_column(String(120), default="adg_sb_v4_exact_01")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)


class DataDoePushLog(Base):
    """Audit log of creative uploads pushed to Amazon Ads via backend connector."""

    __tablename__ = "datadoe_push_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    creative_id: Mapped[str] = mapped_column(String(36), ForeignKey("creative_variants.id"))
    campaign_id: Mapped[str] = mapped_column(String(120))
    ad_group_id: Mapped[str | None] = mapped_column(String(120))
    marketplace: Mapped[str] = mapped_column(String(16), default="US")
    datadoe_job_id: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(32), default="accepted")
    is_mock: Mapped[bool] = mapped_column(Boolean, default=True)
    request_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    response_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class KeywordCreativePerformance(Base):
    """Sponsored Ads keyword-level telemetry paired with the active creative theme."""

    __tablename__ = "keyword_creative_performance"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    product_name: Mapped[str] = mapped_column(String(120), index=True)
    asin: Mapped[str] = mapped_column(String(20), index=True)
    campaign_id: Mapped[str] = mapped_column(String(120), index=True)
    campaign_name: Mapped[str] = mapped_column(String(180))
    ad_type: Mapped[str] = mapped_column(String(40), default="Sponsored Brand")
    keyword: Mapped[str] = mapped_column(String(160), index=True)
    keyword_cluster: Mapped[str] = mapped_column(String(80), index=True)  # e.g. Travel | School | Outdoor Trail
    creative_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("creative_variants.id"))
    active_creative_theme: Mapped[str] = mapped_column(String(120))  # e.g. Travel Lifestyle
    impressions: Mapped[int] = mapped_column(Integer, default=0)
    clicks: Mapped[int] = mapped_column(Integer, default=0)
    ctr: Mapped[float] = mapped_column(Float, default=0.0)
    conversions: Mapped[int] = mapped_column(Integer, default=0)
    cvr: Mapped[float] = mapped_column(Float, default=0.0)
    spend: Mapped[float] = mapped_column(Float, default=0.0)
    sales: Mapped[float] = mapped_column(Float, default=0.0)
    roas: Mapped[float] = mapped_column(Float, default=0.0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)
