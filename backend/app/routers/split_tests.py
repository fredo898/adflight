"""Split Testing, DataDoe Telemetry Sync & AI Strategist routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import CreativeVariant, SplitTest
from app.schemas import (
    SplitTestCreate,
    SplitTestOut,
    StrategistChatRequest,
    StrategistChatResponse,
    VariantMetrics,
)
from app.services.ai_providers import run_ai_strategist
from app.services.datadoe_service import sync_split_test_metrics_from_datadoe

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
    "/{test_id}/sync-datadoe",
    response_model=SplitTestOut,
    summary="Sync latest CTR/CVR/ROAS split-test telemetry from DataDoe",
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
