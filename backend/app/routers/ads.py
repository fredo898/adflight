"""Ads Library & Apify scraping/ingestion routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import BrandAsset, ScrapedAd
from app.schemas import (
    AdAnalysisOut,
    AdChatAssetMatch,
    AdChatRequest,
    AdChatResponse,
    ApifyIngestRequest,
    ApifyIngestResult,
    ApifyScrapeRequest,
    ScrapedAdOut,
    VideoMdExportOut,
    VideoPullRequest,
)
from app.services.ad_analysis_service import (
    analyze_scraped_ad,
    analyze_scraped_ad_with_video_ai,
)
from app.services.apify_service import ingest_raw_items, run_apify_scrape, run_live_video_pull
from app.services.videomd_exporter import build_video_md_document
from app.services.billing_service import charge_usage_tokens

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


@router.get(
    "/{ad_id}/video-md",
    response_model=VideoMdExportOut,
    summary="Export layered VIDEO.md shot-by-shot reverse-engineering spec (pass ?raw=true for direct text/markdown download)",
)
def export_ad_video_md(
    ad_id: str,
    raw: bool = Query(default=False, description="When true, returns raw text/markdown VIDEO.md file instead of JSON."),
    db: Session = Depends(get_db),
) -> Any:
    ad = db.query(ScrapedAd).filter(ScrapedAd.id == ad_id).first()
    if not ad:
        raise HTTPException(status_code=404, detail="Ad not found")
    analysis = analyze_scraped_ad(ad, db=db)
    pkg = build_video_md_document(ad, analysis)
    if raw:
        return PlainTextResponse(
            content=pkg["video_md"],
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{pkg["filename"]}"'},
        )
    return VideoMdExportOut(**pkg)


@router.post(
    "/{ad_id}/chat",
    response_model=AdChatResponse,
    summary="Talk directly to a Sponsored Ad while referencing your uploaded Asset Library to plan & re-engineer a winning creative",
)
async def chat_with_sponsored_ad(
    ad_id: str,
    payload: AdChatRequest,
    db: Session = Depends(get_db),
) -> AdChatResponse:
    ad = db.query(ScrapedAd).filter(ScrapedAd.id == ad_id).first()
    if not ad:
        raise HTTPException(status_code=404, detail="Ad not found")

    analysis = analyze_scraped_ad(ad, db=db)
    asset_query = db.query(BrandAsset)
    if payload.asset_ids:
        assets = asset_query.filter(BrandAsset.id.in_(payload.asset_ids)).all()
    else:
        assets = asset_query.order_by(desc(BrandAsset.created_at)).limit(8).all()

    q_lower = payload.question.lower()
    is_video_ad = "video" in ad.ad_type.lower() or bool(ad.video_url)

    # Decide recommended creative format based on user question + reference ad type
    if "sponsored products video" in q_lower or "sp video" in q_lower or "feature video" in q_lower:
        recommended_format = "Sponsored Products Video"
    elif "sb video" in q_lower or "video" in q_lower or is_video_ad:
        recommended_format = "Sponsored Brands Video" if "banner" not in q_lower and "image" not in q_lower else "Sponsored Brand"
    else:
        recommended_format = "Sponsored Brand"

    # Match relevant brand assets from the Asset Library
    matched: list[AdChatAssetMatch] = []
    kw_tokens = {w for w in f"{ad.search_keyword} {ad.headline} {payload.question}".lower().split() if len(w) > 3}
    scored_assets: list[tuple[int, BrandAsset]] = []
    for a in assets:
        haystack = f"{a.title} {a.asset_type} {' '.join(a.tags or [])}".lower()
        score = sum(2 for tok in kw_tokens if tok in haystack)
        if recommended_format.endswith("Video") and a.asset_type.lower() == "video":
            score += 4
        elif recommended_format == "Sponsored Brand" and a.asset_type.lower() in {"lifestyle", "product photo"}:
            score += 3
        scored_assets.append((score, a))
    scored_assets.sort(key=lambda pair: pair[0], reverse=True)

    for _, a in scored_assets[:3]:
        if a.asset_type.lower() == "video":
            why = "Provides authentic motion B-roll for a 0–3s muted-autoplay hook without black bars."
        elif a.asset_type.lower() == "lifestyle":
            why = "Anchors real-world usage context for Sponsored Brands custom lifestyle imagery (1200×628)."
        else:
            why = "Delivers crisp ≥50% product hero framing for mobile Top-of-Search legibility."
        matched.append(
            AdChatAssetMatch(
                asset_id=a.id,
                title=a.title,
                asset_type=a.asset_type,
                file_url=a.file_url,
                why_use=why,
            )
        )

    asset_names = ", ".join(m.title for m in matched) if matched else "your uploaded hero product assets"
    top_gap = (
        analysis["improvement_opportunities"][0]["action"]
        if analysis.get("improvement_opportunities")
        else "Lead with an immediate 0–3s visual proof frame and tighten headline copy under 45 chars."
    )
    corpus = analysis["database_corpus"]

    reengineer_brief = (
        f"Re-engineer {ad.brand_name}'s {ad.ad_type} running on '{ad.search_keyword}' "
        f"into a higher-converting {recommended_format} using our Asset Library ({asset_names}). "
        f"Address user direction: '{payload.question.strip()}'. "
        f"Apply Amazon compliance (zero text-over-image for SB banners, >=50% product frame, silent-first 0-3s proof hook for video) "
        f"and key upgrade: {top_gap}"
    )

    answer = (
        f"Looking at **{ad.brand_name}** on **\"{ad.search_keyword}\"** (benchmarked against {corpus['total_videos_indexed']} indexed videos "
        f"and {corpus['same_keyword_peers']} peers on this keyword) alongside your **{len(assets)} Asset Library files**: "
        f"pair **{asset_names}** to beat their current hook. "
        f"Specifically, {top_gap} "
        f"Click **Re-Engineer Creative** below to generate a ready-to-test **{recommended_format}** variant and push it straight into your Sponsored Brands v4 split test."
    )

    recommended_creatives = [
        f"SB v4 Custom Lifestyle Banner (1200×628, zero embedded text) combining {matched[0].title if matched else 'your Hero Product'} for '{ad.search_keyword}'",
        f"15s Sponsored Brands Video (16:9 silent autoplay, 0–3s proof hook + upper-safe captions) outperforming {ad.brand_name}",
        f"3× Sponsored Products Feature Videos (6–15s muted, ≥55% product frame, ASIN-named) for top-converting search intent",
    ]

    return AdChatResponse(
        ad_id=ad.id,
        provider_used="adflight-creative-advisor",
        answer=answer,
        matched_assets=matched,
        recommended_creatives=recommended_creatives,
        recommended_format=recommended_format,  # type: ignore[arg-type]
        reengineer_brief=reengineer_brief,
    )


@router.post(
    "/scrape",
    response_model=ApifyIngestResult,
    summary="Pull and clean live Amazon Sponsored Ads for a search keyword (10 usage tokens / $1.00 — 80%+ margin)",
)
async def trigger_apify_scrape(
    payload: ApifyScrapeRequest,
    db: Session = Depends(get_db),
) -> ApifyIngestResult:
    tokens_spent, remaining_tokens, _ = charge_usage_tokens(
        db=db,
        rate_key="scrape_keyword",
        action_label=f"Ad Scrape: '{payload.search_keyword}' ({payload.marketplace})",
    )
    run_id, mode, received, inserted, skipped = await run_apify_scrape(
        db=db,
        search_keyword=payload.search_keyword,
        marketplace=payload.marketplace,
        max_items=payload.max_items,
        max_pages=payload.max_pages,
        use_live_apify=payload.use_live_apify,
    )
    return ApifyIngestResult(
        run_id=run_id,
        mode=mode,  # type: ignore[arg-type]
        received_count=received,
        cleaned_inserted_count=len(inserted),
        duplicates_skipped=skipped,
        tokens_spent=tokens_spent,
        remaining_tokens=remaining_tokens,
        ads=[ScrapedAdOut.model_validate(a) for a in inserted],
    )


@router.post(
    "/pull-videos",
    response_model=ApifyIngestResult,
    summary="Pull actual playable Amazon MP4 product videos for target ASINs (15 usage tokens / $1.50 — 80%+ margin)",
)
async def pull_live_amazon_videos(
    payload: VideoPullRequest,
    db: Session = Depends(get_db),
) -> ApifyIngestResult:
    asins = payload.asins
    if not asins:
        rows = db.query(ScrapedAd.asin).filter(ScrapedAd.asin.isnot(None)).distinct().limit(3).all()
        asins = [r[0] for r in rows if r[0]]
    tokens_spent, remaining_tokens, _ = charge_usage_tokens(
        db=db,
        rate_key="scrape_video_pull",
        action_label=f"Video Scrape: {', '.join(asins[:3])} ({payload.marketplace})",
    )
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
        tokens_spent=tokens_spent,
        remaining_tokens=remaining_tokens,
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
