"""AI Studio creative generation & approval routes."""

from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import BrandAsset, CreativeVariant, ScrapedAd, WorkspaceState
from app.schemas import (
    ComplianceCheckRequest,
    ComplianceCheckResult,
    CreativeGenerateRequest,
    CreativeGenerateResponse,
    CreativeStatusUpdate,
    CreativeVariantOut,
)
from app.services.ai_providers import generate_ad_creatives
from app.services.amazon_compliance import (
    AMAZON_FORMAT_SPECS,
    evaluate_creative_compliance,
)
from app.services.billing_service import (
    charge_usage_tokens,
    is_video_ad_type,
)

router = APIRouter(prefix="/api/v1/studio", tags=["AI Studio"])


@router.get(
    "/amazon-guidelines",
    summary="Inspect official Amazon Ads specs for SB, SD, SBV & SP Multi-Video",
)
def get_amazon_guidelines() -> dict[str, dict]:
    return AMAZON_FORMAT_SPECS


@router.post(
    "/compliance-check",
    response_model=ComplianceCheckResult,
    summary="Pre-validate ad copy, framing, naming & disclosure against Amazon moderation rules",
)
def check_creative_compliance(payload: ComplianceCheckRequest) -> ComplianceCheckResult:
    result = evaluate_creative_compliance(
        ad_type=payload.ad_type,
        headline=payload.headline,
        body_copy=payload.body_copy,
        marketplace=payload.marketplace,
        asin=payload.asin,
        feature_focus=payload.feature_focus,
        contains_embedded_text_on_image=payload.contains_embedded_text_on_image,
        contains_synthetic_human=payload.contains_synthetic_human,
        product_frame_coverage_pct=payload.product_frame_coverage_pct,
    )
    return ComplianceCheckResult(**result)


@router.get("/creatives", response_model=list[CreativeVariantOut], summary="List AI-generated creatives")
def list_creatives(
    approval_status: str | None = None,
    db: Session = Depends(get_db),
) -> list[CreativeVariant]:
    query = db.query(CreativeVariant)
    if approval_status and approval_status.lower() != "all":
        query = query.filter(CreativeVariant.approval_status == approval_status)
    return query.order_by(desc(CreativeVariant.created_at)).all()


@router.post(
    "/generate",
    response_model=CreativeGenerateResponse,
    summary="Generate creatives (0 tokens for static banners/copy; 50 tokens for Video asset production)",
)
async def generate_creatives(
    payload: CreativeGenerateRequest,
    db: Session = Depends(get_db),
) -> CreativeGenerateResponse:
    # Strict metering policy: tokens are ONLY charged for producing video assets (and scraping).
    # Static Sponsored Brand / Display / Products creative generation is included in $1/mo access.
    is_video = is_video_ad_type(payload.ad_type)
    rate_key = "video_asset_standard" if is_video else "static_creative"
    cost, remaining_tokens, _ = charge_usage_tokens(
        db=db,
        rate_key=rate_key,
        action_label=(
            f"Video Asset Production: {payload.ad_type} ({payload.brand_name})"
            if is_video
            else f"Included Static Creative: {payload.ad_type} ({payload.brand_name})"
        ),
    )

    reference_ads = (
        db.query(ScrapedAd).filter(ScrapedAd.id.in_(payload.reference_ad_ids)).all()
        if payload.reference_ad_ids
        else []
    )
    assets = (
        db.query(BrandAsset).filter(BrandAsset.id.in_(payload.asset_ids)).all()
        if payload.asset_ids
        else []
    )

    provider_used, generated_items = await generate_ad_creatives(
        prompt=payload.prompt,
        brand_name=payload.brand_name,
        ad_type=payload.ad_type,
        num_variants=payload.num_variants,
        assets=assets,
        reference_ads=reference_ads,
        provider_override=payload.provider,
    )

    batch_id = f"batch_{uuid4().hex[:10]}"
    created: list[CreativeVariant] = []
    for item in generated_items:
        variant = CreativeVariant(
            batch_id=batch_id,
            variant_label=item["variant_label"],
            ad_type=payload.ad_type,
            brand_name=payload.brand_name,
            headline=item["headline"],
            body_copy=item["body_copy"],
            cta_text=item["cta_text"],
            prompt_used=payload.prompt,
            provider=provider_used,
            model_name=item["model_name"],
            image_url=item["image_url"],
            video_url=item.get("video_url"),
            reference_ad_ids=payload.reference_ad_ids,
            asset_ids=payload.asset_ids,
            approval_status="in_review",
            credits_spent=cost // max(len(generated_items), 1) if cost > 0 else 0,
        )
        db.add(variant)
        created.append(variant)

    db.commit()
    for v in created:
        db.refresh(v)

    return CreativeGenerateResponse(
        batch_id=batch_id,
        provider_used=provider_used,
        credits_spent=cost,
        remaining_credits=remaining_tokens,
        variants=[CreativeVariantOut.model_validate(v) for v in created],
    )


@router.patch(
    "/creatives/{creative_id}/status",
    response_model=CreativeVariantOut,
    summary="Approve or reject a creative (approved / not_approved / pending)",
)
def update_creative_status(
    creative_id: str,
    payload: CreativeStatusUpdate,
    db: Session = Depends(get_db),
) -> CreativeVariant:
    creative = db.query(CreativeVariant).filter(CreativeVariant.id == creative_id).first()
    if not creative:
        raise HTTPException(status_code=404, detail="Creative not found")
    creative.approval_status = payload.approval_status
    if payload.reviewer_note is not None:
        prefix = f"[{payload.reviewer_name}] " if payload.reviewer_name else ""
        creative.reviewer_note = f"{prefix}{payload.reviewer_note}"
    db.commit()
    db.refresh(creative)
    return creative
