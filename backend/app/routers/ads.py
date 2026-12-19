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
    CorpusFlywheelOut,
    GoodVsBadSignal,
    LearnedPatternStat,
    ScaleProjectionTier,
    ScrapedAdOut,
    SerpPlacementShare,
    VideoMdExportOut,
    VideoPullRequest,
)
from app.services.ad_analysis_service import (
    analyze_scraped_ad,
    analyze_scraped_ad_with_video_ai,
)
from app.services.apify_service import ingest_raw_items, run_apify_scrape, run_live_video_pull
from app.services.videomd_exporter import build_video_md_document
from app.services.rea_frame_forensics import decompose_remote_or_local_video
from app.services.billing_service import charge_usage_tokens

router = APIRouter(prefix="/api/v1/ads", tags=["Ads Discovery Library"])


@router.get(
    "/corpus-flywheel",
    response_model=CorpusFlywheelOut,
    summary="Get permanent SQL creative vault stats, learned winning patterns & $100 vs $1,000 corpus scale projections",
)
def get_corpus_flywheel(db: Session = Depends(get_db)) -> CorpusFlywheelOut:
    from app.config import get_settings

    settings = get_settings()
    is_pg = "postgres" in (settings.database_url or "").lower()
    all_ads = db.query(ScrapedAd).all()

    total_sightings = sum((a.sighting_count or 1) for a in all_ads)
    playable_mp4s = sum(1 for a in all_ads if a.video_url)
    brands = {a.brand_name for a in all_ads if a.brand_name}
    keywords = {(a.search_keyword or "").lower() for a in all_ads if a.search_keyword}

    buckets: dict[str, list[ScrapedAd]] = {}
    for a in all_ads:
        pat = a.learned_hook_pattern or "0-3s Visual Proof Hook"
        buckets.setdefault(pat, []).append(a)

    takeaway_map = {
        "0-3s Liquid / Physical Proof Video": "Immediate 0–3s physical/water proof drives highest mobile scroll-stop on muted SERP autoplay.",
        "Hands-On Tactile Demo Video": "Human hands demonstrating fit, stretch, or non-scratch texture lifts buyer trust without voiceover.",
        "Muted-Autoplay Benefit Hook Video": "Upper-third 3–5 word high-contrast captions outperform bottom captions blocked by Amazon's mute bar.",
        "1200x628 Zero-Text Lifestyle Banner": "Full-bleed lifestyle photography with zero embedded text passes SB v4 moderation on first submission.",
        "Multi-Pack Value Story Banner": "Clear pack-count & color-variety hero framing wins comparison clicks on high-volume head terms.",
        "High-Review Social Proof Product Card": "High review velocity paired with 1–5 silent SP Feature Videos captures mid-SERP conversion intent.",
    }

    learned: list[LearnedPatternStat] = []
    for pat_name, items in sorted(buckets.items(), key=lambda kv: len(kv[1]), reverse=True):
        avg_q = round(sum((x.quality_score or 85) for x in items) / max(1, len(items)), 1)
        learned.append(
            LearnedPatternStat(
                pattern_name=pat_name,
                creatives_count=len(items),
                total_sightings=sum((x.sighting_count or 1) for x in items),
                video_count=sum(1 for x in items if x.video_url or "video" in (x.ad_type or "").lower()),
                avg_quality_score=avg_q,
                learning_takeaway=takeaway_map.get(
                    pat_name,
                    "Consistent >=55% product frame fill and clean mobile visual hierarchy correlate with repeat sightings.",
                ),
            )
        )

    serp_placements = [
        SerpPlacementShare(
            placement_type="Sponsored Brands Video (SBV MP4)",
            share_pct="~15%–19% of SERP ads",
            per_page_yield="1–3 playable .mp4 videos / page",
            fields_captured="Direct Asset Library productVideoOptimized.mp4, thumbnail, ASIN, headline, rating, reviews, price",
        ),
        SerpPlacementShare(
            placement_type="Sponsored Brands Headline & Store Spotlight Banners",
            share_pct="~18%–22% of SERP ads",
            per_page_yield="2–3 custom 1200×628 banners / page",
            fields_captured="Custom al-* lifestyle banner image, brand storefront URL (/stores/...), headline, featured ASINs",
        ),
        SerpPlacementShare(
            placement_type="Sponsored Products (Top-of-Search + Mid/Bottom Grid)",
            share_pct="~60%–65% of SERP ads",
            per_page_yield="7–10 product ads / page",
            fields_captured="ASIN, product title, high-res image, price, stars, review count, '9K+ bought in past month' velocity badge",
        ),
    ]

    projections = [
        ScaleProjectionTier(
            budget_usd=100,
            cost_per_1k_usd=3.0,
            actor_mode="Current Ads Scraper ($3 / 1k ads)",
            total_sponsored_ads=33300,
            estimated_sb_videos_mp4=5000,
            estimated_unique_sb_videos=3200,
            estimated_sb_banners=6600,
            estimated_sp_product_ads=21700,
            keywords_covered_2pages=1350,
            intelligence_unlock="Category Benchmark Moat: 3,200+ unique playable SBV MP4s across ~27 Amazon niches (50 keywords each) — statistically solid hook & framing benchmarks.",
        ),
        ScaleProjectionTier(
            budget_usd=1000,
            cost_per_1k_usd=3.0,
            actor_mode="Current Ads Scraper ($3 / 1k ads)",
            total_sponsored_ads=333300,
            estimated_sb_videos_mp4=50000,
            estimated_unique_sb_videos=28000,
            estimated_sb_banners=66600,
            estimated_sp_product_ads=216700,
            keywords_covered_2pages=13500,
            intelligence_unlock="Winner-Survival Learning Moat: 333k rows & 28k+ unique MP4s — enables weekly re-scans to detect '30+ Day Evergreen Winners' (ads profitable enough to stay live for months) + pgvector hook matching.",
        ),
        ScaleProjectionTier(
            budget_usd=1000,
            cost_per_1k_usd=1.0,
            actor_mode="Optimized Sibling Search Actor ($1 / 1k ads)",
            total_sponsored_ads=1000000,
            estimated_sb_videos_mp4=150000,
            estimated_unique_sb_videos=75000,
            estimated_sb_banners=200000,
            estimated_sp_product_ads=650000,
            keywords_covered_2pages=40000,
            intelligence_unlock="1-Million-Row Cross-Amazon Moat: 1M+ placements & 75k+ unique SB Videos across 40,000 buyer keywords — near-complete visibility into US Amazon video creative trends.",
        ),
    ]

    good_vs_bad_signals = [
        GoodVsBadSignal(
            signal_name="1. Longitudinal Ad Survival (Weekly Re-Scrape Sightings)",
            weight_pct=40,
            how_measured="Tracks first_seen_at, last_seen_at, and sighting_count across weekly SERP re-scrapes in PostgreSQL.",
            good_winner_threshold="Active 28–60+ days (4+ weekly sightings on Page 1) — profitable enough to keep paying Amazon CPC.",
            bad_loser_threshold="Churned <14 days (1–2 sightings then replaced by another creative on the same ASIN) — negative training label.",
            unlocked_at_budget="$1,000+ (requires multi-week re-scraping; $100 only buys a single t=0 snapshot with zero survival labels!)",
        ),
        GoodVsBadSignal(
            signal_name="2. Auction Rank & Page-1 Top-of-Search Persistence",
            weight_pct=25,
            how_measured="Amazon ranks ads by Bid × Expected CTR. Tracks whether an SB Video holds Page 1 Slot #1 vs drifting to Page 2/3.",
            good_winner_threshold="Holds Page 1 Top-of-Search / Row 1 SBV across multiple keywords.",
            bad_loser_threshold="Drops from Page 1 -> Page 2/3 -> disappears (lost Amazon's expected-CTR auction).",
            unlocked_at_budget="$1,000+ (multi-page, multi-week rank trajectory)",
        ),
        GoodVsBadSignal(
            signal_name="3. ASIN Monthly Purchase Velocity & Review Delta",
            weight_pct=15,
            how_measured="Captures Amazon's '9K+ bought in past month' badge + review_count delta between scrapes.",
            good_winner_threshold="1K+ to 10K+ monthly unit velocity or rising review velocity during flight.",
            bad_loser_threshold="Stagnant <50/mo velocity despite active ad spend.",
            unlocked_at_budget="$100 baseline snapshot + $1,000 delta velocity",
        ),
        GoodVsBadSignal(
            signal_name="4. First-Party Client SB v4 Split-Test CTR / CVR / ROAS",
            weight_pct=20,
            how_measured="Ground-truth adId-level CTR, CVR, and ROAS synced from connected AdFlight client campaigns.",
            good_winner_threshold="Statistically significant split-test winner (>=90% confidence, +20% CTR/ROAS lift).",
            bad_loser_threshold="Paused split-test loser creative.",
            unlocked_at_budget="Client-Funded Flywheel ($0 scrape cost — compounds with every client test)",
        ),
    ]

    why_1000_beats_100 = (
        "A $100 budget (33k placements) only buys a single 1-time snapshot — mixing brand-new losing ad tests with evergreen winners, "
        "giving ZERO labels for which ads actually convert. A $1,000 budget (333k placements @ $3/1k, or 1,000,000 @ $1/1k) unlocks "
        "WEEKLY RE-SCRAPING across thousands of keywords: ads that survive 30–60+ days on Page 1 become labeled POSITIVE winners, "
        "while ads killed or swapped within 7–14 days become labeled NEGATIVE losers — giving your AI clean supervised training pairs."
    )

    return CorpusFlywheelOut(
        storage_engine="PostgreSQL Permanent SQL Vault" if is_pg else "SQLite Local SQL Vault",
        is_persistent_postgres=is_pg,
        total_creatives_stored=len(all_ads),
        total_ad_sightings=total_sightings,
        playable_video_mp4s=playable_mp4s,
        unique_brands_indexed=len(brands),
        unique_keywords_indexed=len(keywords),
        why_1000_beats_100_summary=why_1000_beats_100,
        good_vs_bad_signals=good_vs_bad_signals,
        learned_patterns=learned,
        serp_placements_captured=serp_placements,
        scale_projections=projections,
    )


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
    "/{ad_id}/rea-decompose",
    summary="Run real OpenCV frame-by-frame shot, motion & production forensics (JuneYaooo/rea-video engine) on the ad's MP4",
)
async def run_rea_frame_forensics(
    ad_id: str,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ad = db.query(ScrapedAd).filter(ScrapedAd.id == ad_id).first()
    if not ad:
        raise HTTPException(status_code=404, detail="Ad not found")
    if not ad.video_url:
        raise HTTPException(status_code=400, detail="This ad does not have a playable MP4 video_url.")
    from pathlib import Path

    demo_root = Path(__file__).resolve().parent.parent.parent.parent / "frontend" / "public" / "demo"
    try:
        forensics = await decompose_remote_or_local_video(
            video_url=ad.video_url,
            brand_name=ad.brand_name,
            keyword=ad.search_keyword,
            public_demo_root=demo_root if demo_root.is_dir() else None,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Frame-by-frame MP4 decomposition failed: {exc}") from exc
    return {
        "ad_id": ad.id,
        "brand_name": ad.brand_name,
        "asin": ad.asin,
        "search_keyword": ad.search_keyword,
        "video_url": ad.video_url,
        **forensics,
    }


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
