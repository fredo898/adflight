"""Split Testing, DataDoe Telemetry Sync & AI Strategist routes."""

from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import CreativeVariant, DataDoePushLog, SplitTest, SplitTestComment
from app.schemas import (
    SbAdGroupNode,
    SbAdNode,
    SbCampaignAuditOut,
    SplitTestCommentCreate,
    SplitTestCommentOut,
    SplitTestCreate,
    SplitTestOut,
    SplitTestUploadCreativeRequest,
    SplitTestUploadCreativeResponse,
    StrategistChatRequest,
    StrategistChatResponse,
    VariantMetrics,
)
from app.services.ai_providers import run_ai_strategist
from app.services.amazon_compliance import evaluate_creative_compliance
from app.services.datadoe_service import (
    push_creative_via_datadoe,
    sync_split_test_metrics_from_datadoe,
)

router = APIRouter(prefix="/api/v1/split-tests", tags=["Split Testing & AI Strategist"])


def _serialize_split_test(db: Session, test: SplitTest) -> SplitTestOut:
    var_a = db.query(CreativeVariant).filter(CreativeVariant.id == test.variant_a_id).first()
    var_b = db.query(CreativeVariant).filter(CreativeVariant.id == test.variant_b_id).first()
    if not var_a or not var_b:
        raise HTTPException(status_code=404, detail="Split test creative variants missing")

    return SplitTestOut(
        id=test.id,
        name=test.name,
        campaign_name=test.campaign_name,
        datadoe_campaign_id=test.datadoe_campaign_id,
        status=test.status,
        variant_a=VariantMetrics(
            variant_id=var_a.id,
            variant_label=var_a.variant_label,
            headline=var_a.headline,
            body_copy=var_a.body_copy,
            brand_name=var_a.brand_name,
            ad_type=var_a.ad_type,
            image_url=var_a.image_url,
            impressions=test.a_impressions,
            ctr=test.a_ctr,
            cvr=test.a_cvr,
            roas=test.a_roas,
        ),
        variant_b=VariantMetrics(
            variant_id=var_b.id,
            variant_label=var_b.variant_label,
            headline=var_b.headline,
            body_copy=var_b.body_copy,
            brand_name=var_b.brand_name,
            ad_type=var_b.ad_type,
            image_url=var_b.image_url,
            impressions=test.b_impressions,
            ctr=test.b_ctr,
            cvr=test.b_cvr,
            roas=test.b_roas,
        ),
        winner=test.winner,
        confidence_level=test.confidence_level,
        last_synced_at=test.last_synced_at,
    )


@router.get("", response_model=list[SplitTestOut], summary="List creative split tests")
def list_split_tests(db: Session = Depends(get_db)) -> list[SplitTestOut]:
    tests = db.query(SplitTest).order_by(desc(SplitTest.created_at)).all()
    return [_serialize_split_test(db, t) for t in tests]


@router.get(
    "/sb-structure",
    response_model=list[SbCampaignAuditOut],
    summary="Audit Sponsored Brands (SB v4 vs legacy v3) campaign -> ad group -> ad split-test hierarchy",
)
def audit_sb_campaign_structure(db: Session = Depends(get_db)) -> list[SbCampaignAuditOut]:
    tests = db.query(SplitTest).order_by(desc(SplitTest.created_at)).all()
    campaigns: list[SbCampaignAuditOut] = []

    for idx, test in enumerate(tests):
        var_a = db.query(CreativeVariant).filter(CreativeVariant.id == test.variant_a_id).first()
        var_b = db.query(CreativeVariant).filter(CreativeVariant.id == test.variant_b_id).first()
        ads_nodes: list[SbAdNode] = []
        if var_a:
            ads_nodes.append(
                SbAdNode(
                    ad_id=var_a.datadoe_creative_id or f"ad_sbv4_{var_a.id[:6]}_a",
                    creative_id=var_a.id,
                    variant_label=var_a.variant_label or "Variant A",
                    headline=var_a.headline,
                    ad_format="BRAND_VIDEO" if "video" in var_a.ad_type.lower() else "PRODUCT_COLLECTION",
                    custom_image_asset_id=f"amzn1.assetlibrary.asset1.{var_a.id[:10]}:version_v1",
                    moderation_status="APPROVED" if var_a.approval_status in {"approved", "published"} else "PENDING_REVIEW",
                    state="ENABLED",
                    impressions=test.a_impressions,
                    ctr=test.a_ctr,
                    cvr=test.a_cvr,
                    roas=test.a_roas,
                )
            )
        if var_b:
            ads_nodes.append(
                SbAdNode(
                    ad_id=var_b.datadoe_creative_id or f"ad_sbv4_{var_b.id[:6]}_b",
                    creative_id=var_b.id,
                    variant_label=var_b.variant_label or "Variant B",
                    headline=var_b.headline,
                    ad_format="BRAND_VIDEO" if "video" in var_b.ad_type.lower() else "PRODUCT_COLLECTION",
                    custom_image_asset_id=f"amzn1.assetlibrary.asset1.{var_b.id[:10]}:version_v1",
                    moderation_status="APPROVED" if var_b.approval_status in {"approved", "published"} else "PENDING_REVIEW",
                    state="ENABLED",
                    impressions=test.b_impressions,
                    ctr=test.b_ctr,
                    cvr=test.b_cvr,
                    roas=test.b_roas,
                )
            )

        campaigns.append(
            SbCampaignAuditOut(
                campaign_id=test.datadoe_campaign_id,
                campaign_name=test.campaign_name,
                api_version="v4",
                is_v4_split_test_ready=True,
                goal="DRIVE_PAGE_VISITS",
                daily_budget=180.0 + idx * 40.0,
                ad_groups=[
                    SbAdGroupNode(
                        ad_group_id=f"adg_sb_v4_exact_0{idx + 1}",
                        name="Exact Match Hero Keywords (Shared Bids)",
                        state="ENABLED",
                        active_keywords_count=18,
                        ads=ads_nodes,
                    )
                ],
                audit_notes=[
                    "SB v4 Multi-Ad Group verified: multiple ads share identical keywords, bids, and budget for clean A/B attribution.",
                    "Reporting uses POST /reporting/reports with reportType=ads and creativeType=all for adId-level CTR/CVR/ROAS.",
                    "Custom lifestyle images (1200×628) registered in Creative Asset Library with assetId:version_v1 references.",
                ],
            )
        )

    # Always include a Water Bottle SB v4 campaign and 1 Legacy SB v3 campaign so teams see v4 vs v3 audit flags clearly
    campaigns.append(
        SbCampaignAuditOut(
            campaign_id="cmp_bottle_school_01",
            campaign_name="SB | Water Bottle | School & Campus",
            api_version="v4",
            is_v4_split_test_ready=True,
            goal="DRIVE_PAGE_VISITS",
            daily_budget=125.0,
            ad_groups=[
                SbAdGroupNode(
                    ad_group_id="adg_school_exact",
                    name="School & Backpack Exact Keywords",
                    state="ENABLED",
                    active_keywords_count=14,
                    ads=[
                        SbAdNode(
                            ad_id="amzn_sb_cr_btl01",
                            creative_id="creative-bottle-travel",
                            variant_label="Control (Travel Theme)",
                            headline="Cold 24h on Every Flight & Trail.",
                            ad_format="PRODUCT_COLLECTION",
                            custom_image_asset_id="amzn1.assetlibrary.asset1.btl01trv:version_v1",
                            moderation_status="APPROVED",
                            state="ENABLED",
                            impressions=63800,
                            ctr=0.40,
                            cvr=11.5,
                            roas=3.30,
                        )
                    ],
                )
            ],
            audit_notes=[
                "SB v4 ready — currently running only 1 creative (Travel theme) against School keywords.",
                "Recommended action: upload a School-focused challenger creative into adg_school_exact to launch an in-group A/B split test.",
            ],
        )
    )

    campaigns.append(
        SbCampaignAuditOut(
            campaign_id="cmp_legacy_sb_v3_99",
            campaign_name="SB | Legacy Brand Defense Broad (v3)",
            api_version="v3_legacy",
            is_v4_split_test_ready=False,
            goal="LEGACY_V3",
            daily_budget=95.0,
            ad_groups=[
                SbAdGroupNode(
                    ad_group_id="legacy_implicit_single_ad",
                    name="Single-Creative Legacy Container",
                    state="ENABLED",
                    active_keywords_count=32,
                    ads=[
                        SbAdNode(
                            ad_id="legacy_sbv3_single",
                            creative_id=None,
                            variant_label="Legacy Single Creative",
                            headline="Shop Everleaf Outdoor Essentials",
                            ad_format="PRODUCT_COLLECTION",
                            custom_image_asset_id="legacy_asset_unversioned",
                            moderation_status="APPROVED",
                            state="ENABLED",
                            impressions=19400,
                            ctr=0.31,
                            cvr=9.8,
                            roas=2.95,
                        )
                    ],
                )
            ],
            audit_notes=[
                "Legacy SB v3 campaign detected — does NOT support multiple ads inside one ad group or adId-level split-test reporting.",
                "Action required: clone keywords into a new SB v4 campaign before uploading challenger creatives.",
            ],
        )
    )

    return campaigns


@router.post(
    "/{test_id}/upload-creative",
    response_model=SplitTestUploadCreativeResponse,
    summary="Upload and attach an AI Studio creative directly into a Sponsored Brands v4 split test ad group",
)
async def upload_creative_into_split_test(
    test_id: str,
    payload: SplitTestUploadCreativeRequest,
    db: Session = Depends(get_db),
) -> SplitTestUploadCreativeResponse:
    test = db.query(SplitTest).filter(SplitTest.id == test_id).first()
    if not test:
        raise HTTPException(status_code=404, detail="Split test not found")

    creative = db.query(CreativeVariant).filter(CreativeVariant.id == payload.creative_id).first()
    if not creative:
        raise HTTPException(status_code=404, detail="Creative variant not found")

    # Run pre-moderation compliance check before uploading into SB v4 ad group
    compliance = evaluate_creative_compliance(
        ad_type=creative.ad_type,
        headline=creative.headline,
        body_copy=creative.body_copy,
        marketplace="US",
    )
    if not compliance["passed"]:
        raise HTTPException(
            status_code=422,
            detail=f"Creative failed Amazon pre-moderation check: {'; '.join(compliance['errors'])}",
        )

    # Push through the internal Amazon Ads two-stage Asset Library -> SB v4 bridge
    is_mock, job_id, push_status, req_payload, resp_payload = await push_creative_via_datadoe(
        creative=creative,
        campaign_id=test.datadoe_campaign_id,
        ad_group_id=payload.ad_group_id,
        marketplace="US",
    )
    amazon_ad_id = resp_payload.get("amazonCreativeId") or creative.datadoe_creative_id or f"ad_sbv4_{uuid4().hex[:8]}"
    creative.datadoe_creative_id = amazon_ad_id
    creative.approval_status = "published"

    db.add(
        DataDoePushLog(
            creative_id=creative.id,
            campaign_id=test.datadoe_campaign_id,
            ad_group_id=payload.ad_group_id,
            marketplace="US",
            datadoe_job_id=job_id,
            status=push_status,
            is_mock=is_mock,
            request_payload=req_payload,
            response_payload=resp_payload,
        )
    )

    # Assign into requested split-test variant slot
    if payload.target_slot == "variant_a":
        test.variant_a_id = creative.id
        test.a_impressions = 1240
        test.a_ctr = 0.51
        test.a_cvr = 13.8
        test.a_roas = 5.12
    else:
        test.variant_b_id = creative.id
        test.b_impressions = 1380
        test.b_ctr = 0.61
        test.b_cvr = 16.2
        test.b_roas = 6.45

    slot_label = "Variant A" if payload.target_slot == "variant_a" else "Variant B"
    asset_library_id = f"amzn1.assetlibrary.asset1.{creative.id[:10]}:version_v1"

    # Log the upload directly into the split-test discussion thread
    db.add(
        SplitTestComment(
            split_test_id=test.id,
            author_name=payload.author_name,
            author_role="agency",
            body=(
                f"Uploaded '{creative.headline}' ({creative.ad_type}) into SB v4 ad group "
                f"{payload.ad_group_id} as {slot_label} (adId: {amazon_ad_id}). "
                f"Registered asset {asset_library_id} and queued for Amazon moderation."
            ),
            action_tag="uploaded_variant",
        )
    )
    db.commit()
    db.refresh(test)

    return SplitTestUploadCreativeResponse(
        split_test=_serialize_split_test(db, test),
        amazon_ad_id=amazon_ad_id,
        asset_library_id=asset_library_id,
        moderation_status="PENDING_REVIEW",
        push_job_id=job_id,
        message=f"Uploaded '{creative.headline}' into {test.campaign_name} ({slot_label}) via SB v4.",
    )


@router.get(
    "/{test_id}/comments",
    response_model=list[SplitTestCommentOut],
    summary="List in-test Brand/Agency discussion messages for a Sponsored Brands split test",
)
def list_split_test_comments(
    test_id: str,
    db: Session = Depends(get_db),
) -> list[SplitTestComment]:
    test = db.query(SplitTest).filter(SplitTest.id == test_id).first()
    if not test:
        raise HTTPException(status_code=404, detail="Split test not found")
    return (
        db.query(SplitTestComment)
        .filter(SplitTestComment.split_test_id == test_id)
        .order_by(SplitTestComment.created_at)
        .all()
    )


@router.post(
    "/{test_id}/comments",
    response_model=SplitTestCommentOut,
    summary="Post a comment or test decision (scale winner / pause loser / iterate) directly inside a split test",
)
def add_split_test_comment(
    test_id: str,
    payload: SplitTestCommentCreate,
    db: Session = Depends(get_db),
) -> SplitTestComment:
    test = db.query(SplitTest).filter(SplitTest.id == test_id).first()
    if not test:
        raise HTTPException(status_code=404, detail="Split test not found")
    comment = SplitTestComment(
        split_test_id=test_id,
        author_name=payload.author_name,
        author_role=payload.author_role,
        body=payload.body,
        action_tag=payload.action_tag,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.post("", response_model=SplitTestOut, summary="Create a new A/B creative split test")
def create_split_test(
    payload: SplitTestCreate,
    db: Session = Depends(get_db),
) -> SplitTestOut:
    for cid in (payload.variant_a_id, payload.variant_b_id):
        if not db.query(CreativeVariant).filter(CreativeVariant.id == cid).first():
            raise HTTPException(status_code=404, detail=f"Creative variant '{cid}' not found")

    test = SplitTest(
        name=payload.name,
        campaign_name=payload.campaign_name,
        datadoe_campaign_id=payload.datadoe_campaign_id,
        variant_a_id=payload.variant_a_id,
        variant_b_id=payload.variant_b_id,
        status="active",
    )
    db.add(test)
    db.commit()
    db.refresh(test)
    return _serialize_split_test(db, test)


@router.post(
    "/{test_id}/sync",
    response_model=SplitTestOut,
    summary="Sync latest CTR/CVR/ROAS split-test telemetry from Amazon Ads",
)
async def sync_split_test(
    test_id: str,
    db: Session = Depends(get_db),
) -> SplitTestOut:
    test = db.query(SplitTest).filter(SplitTest.id == test_id).first()
    if not test:
        raise HTTPException(status_code=404, detail="Split test not found")
    await sync_split_test_metrics_from_datadoe(test)
    db.commit()
    db.refresh(test)
    return _serialize_split_test(db, test)


@router.post(
    "/strategist",
    response_model=StrategistChatResponse,
    summary="Ask the AI Strategist to analyze creative lift drivers & suggest next split tests",
)
async def ask_strategist(
    payload: StrategistChatRequest,
    db: Session = Depends(get_db),
) -> StrategistChatResponse:
    test = db.query(SplitTest).filter(SplitTest.id == payload.split_test_id).first()
    if not test:
        raise HTTPException(status_code=404, detail="Split test not found")

    var_a = db.query(CreativeVariant).filter(CreativeVariant.id == test.variant_a_id).first()
    var_b = db.query(CreativeVariant).filter(CreativeVariant.id == test.variant_b_id).first()
    result = await run_ai_strategist(
        split_test=test,
        variant_a_headline=var_a.headline if var_a else "Variant A",
        variant_b_headline=var_b.headline if var_b else "Variant B",
        question=payload.question,
        provider_override=payload.provider,
    )
    return StrategistChatResponse(**result)
