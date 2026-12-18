"""Ads Library & Apify scraping/ingestion routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ScrapedAd
from app.schemas import (
    ApifyIngestRequest,
    ApifyIngestResult,
    ApifyScrapeRequest,
    ScrapedAdOut,
)
from app.services.apify_service import ingest_raw_items, run_apify_scrape

router = APIRouter(prefix="/api/v1/ads", tags=["Ads Discovery Library"])


@router.get("", response_model=list[ScrapedAdOut], summary="List cleaned Amazon Sponsored Ads")
def list_ads(
    ad_type: str | None = Query(default=None, description="Filter by Sponsored Brand, Sponsored Display, or Sponsored Products"),
    q: str | None = Query(default=None, description="Search headline, brand, or keyword"),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[ScrapedAd]:
    query = db.query(ScrapedAd)
    if ad_type and ad_type.lower() != "all":
        query = query.filter(ScrapedAd.ad_type == ad_type)
    if q:
        pattern = f"%{q.strip()}%"
        query = query.filter(
            (ScrapedAd.headline.ilike(pattern))
            | (ScrapedAd.brand_name.ilike(pattern))
            | (ScrapedAd.search_keyword.ilike(pattern))
        )
    return query.order_by(desc(ScrapedAd.created_at)).limit(limit).all()


@router.post(
    "/scrape",
    response_model=ApifyIngestResult,
    summary="Pull and clean live Amazon Sponsored Ads for a search keyword",
)
async def trigger_apify_scrape(
    payload: ApifyScrapeRequest,
    db: Session = Depends(get_db),
) -> ApifyIngestResult:
    run_id, mode, received, inserted, skipped = await run_apify_scrape(
        db=db,
        search_keyword=payload.search_keyword,
        marketplace=payload.marketplace,
        max_items=payload.max_items,
        use_live_apify=payload.use_live_apify,
    )
    return ApifyIngestResult(
        run_id=run_id,
        mode=mode,  # type: ignore[arg-type]
        received_count=received,
        cleaned_inserted_count=len(inserted),
        duplicates_skipped=skipped,
        ads=[ScrapedAdOut.model_validate(a) for a in inserted],
    )


@router.post(
    "/ingest-apify",
    response_model=ApifyIngestResult,
    summary="Ingest and normalize raw search-ad JSON payloads",
)
def ingest_apify_webhook(
    payload: ApifyIngestRequest,
    db: Session = Depends(get_db),
) -> ApifyIngestResult:
    run_id, inserted, skipped = ingest_raw_items(
        db=db,
        items=payload.items,
        search_keyword=payload.search_keyword,
        marketplace=payload.marketplace,
        apify_run_id=payload.apify_run_id,
    )
    return ApifyIngestResult(
        run_id=run_id,
        mode="direct_ingest",
        received_count=len(payload.items),
        cleaned_inserted_count=len(inserted),
        duplicates_skipped=skipped,
        ads=[ScrapedAdOut.model_validate(a) for a in inserted],
    )
