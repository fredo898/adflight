"""Brand & Product Reverse-Engineering Playbook routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import (
    BrandKeywordPreviewRequest,
    BrandPlaybookOut,
    BrandPlaybookRequest,
    KeywordClusterItem,
)
from app.services.brand_playbook_service import (
    expand_product_keywords,
    run_brand_reverse_engineering_playbook,
)

router = APIRouter(prefix="/api/v1/brands", tags=["Brand & Product Reverse-Engineering"])


@router.post(
    "/keywords",
    response_model=list[KeywordClusterItem],
    summary="Expand a Brand + Product into high-intent Amazon buyer keyword clusters",
)
def preview_brand_keywords(payload: BrandKeywordPreviewRequest) -> list[KeywordClusterItem]:
    clusters = expand_product_keywords(
        brand_name=payload.brand_name,
        product_name=payload.product_name,
        extra_keywords=payload.extra_keywords,
    )
    return [KeywordClusterItem(**c) for c in clusters]


@router.post(
    "/reverse-engineer",
    response_model=BrandPlaybookOut,
    summary="Upload Brand + Product -> scan category keywords -> reverse-engineer winning ads & videos into a VIDEO.md remake playbook",
)
async def reverse_engineer_brand_product(
    payload: BrandPlaybookRequest,
    db: Session = Depends(get_db),
) -> BrandPlaybookOut:
    result = await run_brand_reverse_engineering_playbook(
        db=db,
        brand_name=payload.brand_name,
        product_name=payload.product_name,
        asin=payload.asin,
        extra_keywords=payload.extra_keywords,
        marketplace=payload.marketplace,
        run_live_scrape=payload.run_live_scrape,
        max_keywords_to_scrape=payload.max_keywords_to_scrape,
    )
    return BrandPlaybookOut(**result)
