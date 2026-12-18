"""$1/mo Base Plan + 80%-Margin Token Metering Service.

Metering Policy (strictly enforced):
- Base Platform Access: $1.00/mo ($12/yr recommended to avoid 33% Stripe fee on standalone $1 charges).
- Tokens are ONLY charged for two usage categories:
    1. `scraping`     -> Apify Amazon SERP & live SB/SP video scraping
    2. `video_asset`  -> AI Sponsored Brands / Sponsored Products video asset production
- Everything else is 0 tokens (included in $1/mo access):
    static banners, copywriting, Talk-to-Ad, AI Strategist, asset uploads, review links,
    brand/agency discussions, MCP queries, and Amazon Ads / DataDoe publishing.

Margin Math (1 token = $0.10):
- Retail Price ~= 6x Raw COGS so that after ~3.5% blended Stripe processing fees on prepaid
  credit packs ($20/$50/$100), net gross margin stays >= 80%.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fastapi import HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import UsageLedgerEntry, WorkspaceState


@dataclass(frozen=True)
class UsageRateItem:
    key: str
    category: str  # scraping | video_asset | included_free
    label: str
    tokens: int
    retail_usd: float
    estimated_cogs_usd: float
    net_margin_pct: float
    description: str


TOKEN_VALUE_USD = 0.10
STRIPE_BLENDED_FEE_RATE = 0.035  # 2.9% + $0.30 amortized over $20-$100 credit packs

USAGE_RATE_CARD: dict[str, UsageRateItem] = {
    "scrape_keyword": UsageRateItem(
        key="scrape_keyword",
        category="scraping",
        label="Live Amazon Ad Search Scrape",
        tokens=10,
        retail_usd=1.00,
        estimated_cogs_usd=0.15,
        net_margin_pct=81.5,
        description="Apify Amazon SERP + Sponsored Brands/Products extraction, deduplication & enrichment.",
    ),
    "scrape_video_pull": UsageRateItem(
        key="scrape_video_pull",
        category="scraping",
        label="Live ASIN Video MP4 Pull",
        tokens=15,
        retail_usd=1.50,
        estimated_cogs_usd=0.22,
        net_margin_pct=81.8,
        description="Direct Amazon ASIN video & playable SBV MP4 scraping batch.",
    ),
    "video_asset_standard": UsageRateItem(
        key="video_asset_standard",
        category="video_asset",
        label="AI Video Asset Production (15s SB/SP Video)",
        tokens=50,
        retail_usd=5.00,
        estimated_cogs_usd=0.80,
        net_margin_pct=80.5,
        description="Generate a 15s muted-first Sponsored Brands or Sponsored Products feature video asset.",
    ),
    "video_asset_premium": UsageRateItem(
        key="video_asset_premium",
        category="video_asset",
        label="AI Video Asset Production (30s Studio SB Video)",
        tokens=150,
        retail_usd=15.00,
        estimated_cogs_usd=2.40,
        net_margin_pct=80.5,
        description="High-craft 30s multi-scene Sponsored Brands video asset ready for Creative Asset Library.",
    ),
    "static_creative": UsageRateItem(
        key="static_creative",
        category="included_free",
        label="Static Banner / Copy Generation",
        tokens=0,
        retail_usd=0.00,
        estimated_cogs_usd=0.00,
        net_margin_pct=100.0,
        description="Included in $1/mo access — Sponsored Brand banners, Display images & headline variants cost 0 tokens.",
    ),
    "platform_workflows": UsageRateItem(
        key="platform_workflows",
        category="included_free",
        label="Talk-to-Ad, Strategist, Approvals & Amazon Ads Push",
        tokens=0,
        retail_usd=0.00,
        estimated_cogs_usd=0.00,
        net_margin_pct=100.0,
        description="Included in $1/mo access — unlimited brand/agency review threads, MCP, DataDoe sync & publishing.",
    ),
}

TOPUP_PACKS: dict[str, dict[str, Any]] = {
    "starter_20": {
        "pack_id": "starter_20",
        "label": "Starter Usage Pack",
        "price_usd": 20.00,
        "tokens": 200,
        "est_stripe_fee_usd": 0.88,
        "approx_scrapes": 20,
        "approx_15s_videos": 4,
    },
    "growth_50": {
        "pack_id": "growth_50",
        "label": "Growth Usage Pack",
        "price_usd": 50.00,
        "tokens": 500,
        "est_stripe_fee_usd": 1.75,
        "approx_scrapes": 50,
        "approx_15s_videos": 10,
    },
    "agency_100": {
        "pack_id": "agency_100",
        "label": "Agency Scale Pack",
        "price_usd": 100.00,
        "tokens": 1000,
        "est_stripe_fee_usd": 3.20,
        "approx_scrapes": 100,
        "approx_15s_videos": 20,
    },
}

VIDEO_AD_TYPES = {"Sponsored Brands Video", "Sponsored Products Video"}


def is_video_ad_type(ad_type: str) -> bool:
    return ad_type in VIDEO_AD_TYPES or "video" in ad_type.lower()


def get_or_create_workspace(db: Session) -> WorkspaceState:
    workspace = db.query(WorkspaceState).first()
    if not workspace:
        workspace = WorkspaceState(
            id=1,
            workspace_name="Everleaf x Northstar Agency",
            ai_credits=2450,
            plan_name="$1/mo Access + Usage",
            base_plan_monthly_usd=1.00,
        )
        db.add(workspace)
        db.commit()
        db.refresh(workspace)
    return workspace


def charge_usage_tokens(
    db: Session,
    rate_key: str,
    action_label: str,
    reference_id: str | None = None,
    multiplier: int = 1,
) -> tuple[int, int, UsageLedgerEntry]:
    """Deduct tokens for Scraping or Video Asset Production and log 80%-margin economics.

    Returns: (tokens_spent, remaining_tokens, ledger_entry)
    """
    rate = USAGE_RATE_CARD[rate_key]
    workspace = get_or_create_workspace(db)
    tokens_cost = rate.tokens * max(multiplier, 1)

    if tokens_cost > 0 and workspace.ai_credits < tokens_cost:
        raise HTTPException(
            status_code=402,
            detail=(
                f"Insufficient usage tokens: {action_label} requires {tokens_cost} tokens "
                f"(${tokens_cost * TOKEN_VALUE_USD:.2f}), balance is {workspace.ai_credits}."
            ),
        )

    retail_usd = round(tokens_cost * TOKEN_VALUE_USD, 4)
    cogs_usd = round(rate.estimated_cogs_usd * max(multiplier, 1), 4)
    stripe_fee_usd = round(retail_usd * STRIPE_BLENDED_FEE_RATE, 4) if retail_usd > 0 else 0.0
    net_margin_pct = (
        round(((retail_usd - cogs_usd - stripe_fee_usd) / retail_usd) * 100.0, 1)
        if retail_usd > 0
        else 100.0
    )

    if tokens_cost > 0:
        workspace.ai_credits -= tokens_cost

    entry = UsageLedgerEntry(
        action_type=rate.category,
        action_label=action_label,
        tokens_delta=-tokens_cost,
        retail_usd=retail_usd,
        estimated_cogs_usd=cogs_usd,
        stripe_fee_usd=stripe_fee_usd,
        net_margin_pct=net_margin_pct,
        reference_id=reference_id,
    )
    db.add(entry)
    db.commit()
    db.refresh(workspace)
    db.refresh(entry)
    return tokens_cost, workspace.ai_credits, entry


def topup_tokens(db: Session, pack_id: str) -> tuple[int, int, UsageLedgerEntry]:
    if pack_id not in TOPUP_PACKS:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown pack_id '{pack_id}'. Valid packs: {', '.join(TOPUP_PACKS.keys())}",
        )
    pack = TOPUP_PACKS[pack_id]
    workspace = get_or_create_workspace(db)
    workspace.ai_credits += int(pack["tokens"])

    entry = UsageLedgerEntry(
        action_type="topup",
        action_label=f"Prepaid Top-Up: {pack['label']} (${pack['price_usd']:.0f})",
        tokens_delta=int(pack["tokens"]),
        retail_usd=float(pack["price_usd"]),
        estimated_cogs_usd=0.0,
        stripe_fee_usd=float(pack["est_stripe_fee_usd"]),
        net_margin_pct=round(
            ((float(pack["price_usd"]) - float(pack["est_stripe_fee_usd"])) / float(pack["price_usd"])) * 100.0,
            1,
        ),
        reference_id=pack_id,
    )
    db.add(entry)
    db.commit()
    db.refresh(workspace)
    db.refresh(entry)
    return int(pack["tokens"]), workspace.ai_credits, entry


def build_billing_summary(db: Session) -> dict[str, Any]:
    settings = get_settings()
    workspace = get_or_create_workspace(db)
    entries = db.query(UsageLedgerEntry).order_by(desc(UsageLedgerEntry.created_at)).limit(50).all()

    billable_entries = [e for e in entries if e.action_type in {"scraping", "video_asset"} and e.retail_usd > 0]
    total_retail = round(sum(e.retail_usd for e in billable_entries), 2)
    total_cogs = round(sum(e.estimated_cogs_usd for e in billable_entries), 2)
    total_stripe = round(sum(e.stripe_fee_usd for e in billable_entries), 2)
    realized_margin_pct = (
        round(((total_retail - total_cogs - total_stripe) / total_retail) * 100.0, 1)
        if total_retail > 0
        else settings.target_gross_margin_pct
    )

    return {
        "plan_name": "$1/mo Access + Usage",
        "base_plan_monthly_usd": settings.base_plan_monthly_usd,
        "recommended_annual_usd": settings.base_plan_annual_usd,
        "stripe_billing_note": (
            "Bill $12/year ($1/mo annually) or combine the $1/mo base fee with prepaid usage credit packs "
            "($20/$50/$100) so Stripe's $0.30 fixed fee never erodes a standalone $1 transaction."
        ),
        "token_unit_price_usd": settings.token_unit_price_usd,
        "target_gross_margin_pct": settings.target_gross_margin_pct,
        "remaining_tokens": workspace.ai_credits,
        "remaining_value_usd": round(workspace.ai_credits * settings.token_unit_price_usd, 2),
        "tokens_charged_only_for": ["scraping", "video_asset"],
        "included_free_features": [
            "1-Button Amazon Ads Onboarding (DataDoe branded approval token / LwA)",
            "Static Sponsored Brand & Display Banner / Copy Generation (0 tokens)",
            "Talk-to-Ad Creative Advisor & AI Split-Test Strategist (0 tokens)",
            "Shareable Client Approval Links (Monday.com / Notion) & Review Threads (0 tokens)",
            "Amazon Ads Creative Publishing & Split-Test Telemetry Sync (0 tokens)",
            "Open API & MCP Server Access (0 tokens)",
        ],
        "rate_card": [
            {
                "key": item.key,
                "category": item.category,
                "label": item.label,
                "tokens": item.tokens,
                "retail_usd": item.retail_usd,
                "estimated_cogs_usd": item.estimated_cogs_usd,
                "net_margin_pct": item.net_margin_pct,
                "description": item.description,
            }
            for item in USAGE_RATE_CARD.values()
        ],
        "topup_packs": list(TOPUP_PACKS.values()),
        "realized_usage_retail_usd": total_retail,
        "realized_usage_cogs_usd": total_cogs,
        "realized_stripe_fees_usd": total_stripe,
        "realized_net_margin_pct": realized_margin_pct,
        "recent_ledger": entries[:15],
    }
