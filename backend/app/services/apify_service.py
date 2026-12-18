"""Apify Amazon Ads scraper integration and data cleaning/normalization pipeline.

Handles:
1. Triggering live Apify Amazon Search / Sponsored Ads Actors when APIFY_API_TOKEN is set.
2. Cleaning, classifying (Sponsored Brand / Display / Products), deduplicating,
   and scoring raw Apify dataset items into clean `ScrapedAd` records.
3. Providing a deterministic simulated Apify scrape mode for zero-key open-source demos.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any
from uuid import uuid4

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import ScrapedAd
from app.schemas import RawApifyItem

CLEAN_HTML_RE = re.compile(r"<[^>]+>")
MULTI_SPACE_RE = re.compile(r"\s+")

DEMO_IMAGES = [
    "/demo/everleaf-backpack.jpg",
    "/demo/nexora-desk.jpg",
    "/demo/green-bottle.jpg",
    "/demo/hiking-boot.jpg",
    "/demo/everleaf-hiker.jpg",
    "/demo/alpine-peaks.jpg",
]


def _clean_text(value: str | None, fallback: str = "") -> str:
    if not value:
        return fallback
    text = CLEAN_HTML_RE.sub(" ", value)
    text = MULTI_SPACE_RE.sub(" ", text).strip()
    return text


def _normalize_price(raw_price: Any) -> str | None:
    if raw_price is None:
        return None
    if isinstance(raw_price, dict):
        val = raw_price.get("value") or raw_price.get("amount")
        curr = raw_price.get("currency", "$")
        return f"{curr}{val}" if val is not None else None
    text = str(raw_price).strip()
    return text or None


def _classify_ad_type(raw: RawApifyItem) -> str:
    hint = f"{raw.adType or ''} {raw.placement or ''}".lower()
    if "brand" in hint or "headline" in hint or "top" in hint:
        return "Sponsored Brand"
    if "display" in hint or "retarget" in hint or "detail" in hint:
        return "Sponsored Display"
    if "product" in hint:
        return "Sponsored Products"
    # Fallback heuristic: custom brand headline + no explicit product-only flag -> Sponsored Brand
    if raw.headline and raw.brand:
        return "Sponsored Brand"
    return "Sponsored Products"


def _compute_quality_score(headline: str, subheadline: str, image_url: str, rating: float | None) -> int:
    score = 60
    if 18 <= len(headline) <= 90:
        score += 14
    if len(subheadline) >= 24:
        score += 10
    if image_url and not image_url.startswith("data:"):
        score += 8
    if rating and rating >= 4.4:
        score += 8
    return min(score, 99)


def _extract_tags(keyword: str, brand: str, ad_type: str, headline: str) -> list[str]:
    candidates = {
        ad_type.lower().replace(" ", "-"),
        keyword.lower().split()[0] if keyword.strip() else "amazon",
    }
    lower_h = headline.lower()
    for token in ("eco", "sustainable", "ergonomic", "natural", "rugged", "lightweight", "pro", "organic"):
        if token in lower_h:
            candidates.add(token)
    if brand:
        candidates.add(brand.lower().split()[0])
    return sorted(candidates)[:5]


def normalize_apify_item(
    raw: RawApifyItem,
    search_keyword: str,
    marketplace: str,
    apify_run_id: str,
    idx: int = 0,
) -> dict[str, Any]:
    """Transform one noisy Apify JSON record into a normalized ScrapedAd payload."""
    brand = _clean_text(raw.brand, fallback="Independent Brand")[:120]
    headline = _clean_text(raw.headline or raw.title, fallback=f"{brand} Featured Offer")[:280]
    subheadline = _clean_text(
        raw.description,
        fallback=f"Sponsored placement discovered for '{search_keyword}'.",
    )[:400]
    ad_type = _classify_ad_type(raw)
    placement = _clean_text(
        raw.placement,
        fallback="Top of Search" if ad_type == "Sponsored Brand" else "Product Detail Page",
    )[:64]
    image_url = raw.imageUrl or raw.thumbnailImage or DEMO_IMAGES[idx % len(DEMO_IMAGES)]
    keyword_clean = _clean_text(raw.keyword or search_keyword, fallback="amazon sponsored")[:160]
    price_display = _normalize_price(raw.price)

    dedup_basis = f"{marketplace.upper()}|{ad_type}|{brand.lower()}|{headline.lower()}|{raw.asin or ''}"
    dedup_hash = hashlib.sha256(dedup_basis.encode("utf-8")).hexdigest()

    return {
        "dedup_hash": dedup_hash,
        "asin": (raw.asin or "").strip()[:20] or None,
        "ad_type": ad_type,
        "brand_name": brand,
        "headline": headline,
        "subheadline": subheadline,
        "cta_text": "Shop Store" if ad_type == "Sponsored Brand" else "Shop Now",
        "search_keyword": keyword_clean,
        "marketplace": marketplace.upper(),
        "placement": placement,
        "image_url": image_url,
        "landing_url": raw.url,
        "rating": raw.stars,
        "review_count": raw.reviewsCount,
        "price_display": price_display,
        "quality_score": _compute_quality_score(headline, subheadline, image_url, raw.stars),
        "tags": _extract_tags(keyword_clean, brand, ad_type, headline),
        "apify_run_id": apify_run_id,
        "raw_payload": raw.model_dump(exclude_none=True),
    }


def ingest_raw_items(
    db: Session,
    items: list[RawApifyItem],
    search_keyword: str,
    marketplace: str = "US",
    apify_run_id: str | None = None,
) -> tuple[str, list[ScrapedAd], int]:
    """Clean, deduplicate, and persist Apify items into the ScrapedAd table."""
    run_id = apify_run_id or f"apify_run_{uuid4().hex[:10]}"
    inserted: list[ScrapedAd] = []
    skipped = 0

    for idx, raw in enumerate(items):
        normalized = normalize_apify_item(raw, search_keyword, marketplace, run_id, idx=idx)
        existing = (
            db.query(ScrapedAd)
            .filter(ScrapedAd.dedup_hash == normalized["dedup_hash"])
            .first()
        )
        if existing:
            skipped += 1
            continue
        ad = ScrapedAd(**normalized)
        db.add(ad)
        inserted.append(ad)

    db.commit()
    for ad in inserted:
        db.refresh(ad)

    return run_id, inserted, skipped


def _build_simulated_apify_items(search_keyword: str, max_items: int) -> list[RawApifyItem]:
    """Generate realistic raw Apify Amazon Sponsored Ads records for a search term."""
    kw_title = search_keyword.strip().title()
    templates = [
        RawApifyItem(
            asin="B0DF9TRAIL",
            brand="Everleaf Outdoor Gear",
            adType="Sponsored Brand",
            placement="Top of Search Banner",
            headline=f"{kw_title}: Built for Every Ridge.",
            description=f"Recycled weatherproof fabrics tested for endurance. Discover the {search_keyword} lineup.",
            imageUrl="/demo/everleaf-backpack.jpg",
            stars=4.8,
            reviewsCount=1842,
            price={"value": 129.0, "currency": "$"},
            keyword=search_keyword,
        ),
        RawApifyItem(
            asin="B0CX4DESK9",
            brand="Nexora Workspace",
            adType="Sponsored Display",
            placement="Product Detail Sidebar",
            headline=f"Upgrade Your {kw_title} Setup Today.",
            description=f"Precision-engineered design with lifetime warranty support for demanding buyers of {search_keyword}.",
            imageUrl="/demo/nexora-desk.jpg",
            stars=4.7,
            reviewsCount=934,
            price="$189.99",
            keyword=search_keyword,
        ),
        RawApifyItem(
            asin="B0VZ8FUEL2",
            brand="Verde Fuel",
            adType="Sponsored Products",
            placement="Search Results Row 1",
            headline=f"Clean, High-Performance {kw_title} Essentials",
            description=f"Zero compromise daily performance — top rated in {search_keyword} with Prime 1-day delivery.",
            imageUrl="/demo/green-bottle.jpg",
            stars=4.6,
            reviewsCount=2410,
            price="$42.00",
            keyword=search_keyword,
        ),
        RawApifyItem(
            asin="B0TR3BOOT7",
            brand="Timbercrest Supply",
            adType="Sponsored Brand",
            placement="Top of Search Video",
            headline=f"Trail-Tested {kw_title} for All-Weather Comfort",
            description=f"Hand-finished durability meets ultralight engineering. Shop {search_keyword} bestsellers.",
            imageUrl="/demo/hiking-boot.jpg",
            stars=4.9,
            reviewsCount=612,
            price="$154.50",
            keyword=search_keyword,
        ),
        RawApifyItem(
            asin="B0AL9PEAK1",
            brand="Summit & Pine",
            adType="Sponsored Display",
            placement="Off-Amazon Retargeting",
            headline=f"Explore Further with {kw_title}",
            description=f"Trusted by 50,000+ outdoor adventurers searching for {search_keyword}.",
            imageUrl="/demo/alpine-peaks.jpg",
            stars=4.5,
            reviewsCount=418,
            price="$89.00",
            keyword=search_keyword,
        ),
    ]
    return templates[:max_items]


async def run_apify_scrape(
    db: Session,
    search_keyword: str,
    marketplace: str = "US",
    max_items: int = 5,
    use_live_apify: bool = False,
) -> tuple[str, str, int, list[ScrapedAd], int]:
    """Run Apify Actor (if live + token configured) or clean simulated Apify output."""
    settings = get_settings()

    if use_live_apify and settings.apify_api_token:
        actor_slug = settings.apify_amazon_ads_actor_id.replace("/", "~")
        endpoint = (
            f"https://api.apify.com/v2/acts/{actor_slug}/run-sync-get-dataset-items"
            f"?token={settings.apify_api_token}"
        )
        payload = {
            "categoryOrProductUrls": [
                {"url": f"https://www.amazon.com/s?k={search_keyword.replace(' ', '+')}"}
            ],
            "maxItemsPerStartUrl": max_items,
            "country": marketplace,
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(endpoint, json=payload)
            resp.raise_for_status()
            raw_list = resp.json()

        items = [RawApifyItem.model_validate(item) for item in raw_list if isinstance(item, dict)]
        run_id, inserted, skipped = ingest_raw_items(
            db, items, search_keyword=search_keyword, marketplace=marketplace
        )
        return run_id, "live_apify", len(items), inserted, skipped

    simulated = _build_simulated_apify_items(search_keyword, max_items)
    run_id, inserted, skipped = ingest_raw_items(
        db, simulated, search_keyword=search_keyword, marketplace=marketplace
    )
    return run_id, "simulated_apify", len(simulated), inserted, skipped
