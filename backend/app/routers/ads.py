"""Ads Library & Apify scraping/ingestion routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ScrapedAd
from app.schemas import (
    AdAnalysisOut,
    ApifyIngestRequest,
    ApifyIngestResult,
    ApifyScrapeRequest,
    ScrapedAdOut,
    VideoPullRequest,
)
from app.services.ad_analysis_service import (
    analyze_scraped_ad,
    analyze_scraped_ad_with_video_ai,
)
from app.services.apify_service import ingest_raw_items, run_apify_scrape, run_live_video_pull

router = APIRouter(prefix="/api/v1/ads", tags=["Ads Discovery Library"])


@router.get("", response_model=list[ScrapedAdOut], summary="List cleaned Amazon Sponsored Ads")
def list_ads(
    ad_type: str | None = Query(default=None, description="Filter by Sponsored Brand, Sponsored Display, or Sponsored Products"),
    brand: str | None = Query(default=None, description="Filter by one or more comma-separated brand names"),
    keyword: str | None = Query(default=None, description="Filter by search keyword"),
    q: str | None = Query(default=None, description="Search headline, brand, or keyword"),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[ScrapedAd]:
    query = db.query(ScrapedAd)
    if ad_type and ad_type.lower() != "all":
        query = query.filter(ScrapedAd.ad_type == ad_type)
    if brand:
        brands = [b.strip() for b in brand.split(",") if b.strip()]
        if brands:
            query = query.filter(ScrapedAd.brand_name.in_(brands))
    if keyword and keyword.lower() != "all":
        query = query.filter(ScrapedAd.search_keyword.ilike(f"%{keyword.strip()}%"))
    if q:
        pattern = f"%{q.strip()}%"
        query = query.filter(
            (ScrapedAd.headline.ilike(pattern))
            | (ScrapedAd.brand_name.ilike(pattern))
            | (ScrapedAd.search_keyword.ilike(pattern))
        )
    return query.order_by(desc(ScrapedAd.created_at)).limit(limit).all()


@router.get(
    "/{ad_id}/analysis",
    response_model=AdAnalysisOut,
    summary="Get Video AI creative breakdown & cross-database pattern benchmark",
)
def get_ad_analysis(ad_id: str, db: Session = Depends(get_db)) -> AdAnalysisOut:
    ad = db.query(ScrapedAd).filter(ScrapedAd.id == ad_id).first()
    if not ad:
        raise HTTPException(status_code=404, detail="Ad not found")
    return AdAnalysisOut(**analyze_scraped_ad(ad, db=db))


@router.post(
    "/{ad_id}/video-ai-analyze",
    response_model=AdAnalysisOut,
    summary="Run live Multimodal Video AI (Gemini Vision) frame-by-frame scan on the ad's MP4 & benchmark against video database",
)
async def run_video_ai_analysis(ad_id: str, db: Session = Depends(get_db)) -> AdAnalysisOut:
    ad = db.query(ScrapedAd).filter(ScrapedAd.id == ad_id).first()
    if not ad:
        raise HTTPException(status_code=404, detail="Ad not found")
    return AdAnalysisOut(**(await analyze_scraped_ad_with_video_ai(ad, db=db)))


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
    "/pull-videos",
    response_model=ApifyIngestResult,
    summary="Pull actual playable Amazon MP4 product videos for target ASINs",
)
async def pull_live_amazon_videos(
    payload: VideoPullRequest,
    db: Session = Depends(get_db),
) -> ApifyIngestResult:
    asins = payload.asins
    if not asins:
        rows = db.query(ScrapedAd.asin).filter(ScrapedAd.asin.isnot(None)).distinct().limit(3).all()
        asins = [r[0] for r in rows if r[0]]
    run_id, mode, received, inserted, skipped = await run_live_video_pull(
        db=db,
        asins=asins,
        search_keyword=payload.search_keyword,
        marketplace=payload.marketplace,
        max_reviews_scan=payload.max_reviews_scan,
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
