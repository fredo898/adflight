"""Amazon Ads search discovery and data cleaning/normalization pipeline.

Internally wraps Apify Amazon Search actors when APIFY_API_TOKEN is configured,
while keeping the public API and UI completely white-labeled as AdFlight Live Discovery.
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


def _infer_brand_from_title(title: str | None) -> str:
    """Extract leading brand name from an Amazon product title when brand field is null."""
    clean = _clean_text(title)
    if not clean:
        return "Amazon Brand"
    # Common patterns: "Owala FreeSip...", "Hydro Flask Wide Mouth...", "POWCAN 26 oz..."
    words = clean.split()
    if len(words) >= 2 and words[1][0:1].isupper() and not any(ch.isdigit() for ch in words[1]) and len(words[0]) <= 8:
        # Handle 2-word brands like "Hydro Flask" or "Simple Modern"
        candidate = f"{words[0]} {words[1]}"
        if candidate.lower() in {"hydro flask", "simple modern", "iron flask", "thermo flask", "camelbak", "yeti rambler"}:
            return candidate
    first = re.sub(r"[^A-Za-z0-9&'\-]", "", words[0])
    return first[:60] if first else "Amazon Brand"


def _normalize_price(raw_price: Any) -> str | None:
    if raw_price is None:
        return None
    if isinstance(raw_price, dict):
        if raw_price.get("raw"):
            return str(raw_price["raw"]).strip()
        val = raw_price.get("value") or raw_price.get("amount")
        curr = raw_price.get("currency", "$")
        return f"{curr}{val}" if val is not None else None
    text = str(raw_price).strip()
    return text or None


def _classify_ad_type(raw: RawApifyItem) -> str:
    hint = f"{raw.adType or ''} {raw.placement or ''}".lower()
    if "brand" in hint or "headline" in hint:
        return "Sponsored Brand"
    if "display" in hint or "retarget" in hint or "detail" in hint:
        return "Sponsored Display"
    if "product" in hint or raw.isSponsored:
        return "Sponsored Products"
    if raw.headline and raw.brand:
        return "Sponsored Brand"
    return "Sponsored Products"


def _build_subheadline(raw: RawApifyItem, search_keyword: str, marketplace: str) -> str:
    if raw.description:
        return _clean_text(raw.description)[:400]
    parts: list[str] = []
    if raw.isSponsored:
        parts.append("Sponsored Placement")
    elif raw.positionOnPage:
        parts.append(f"SERP #{raw.positionOnPage} ({marketplace.upper()})")
    if raw.amazonChoiceLabel:
        parts.append(raw.amazonChoiceLabel)
    elif raw.isBestSeller:
        parts.append("Best Seller")
    if raw.badgeText:
        parts.append(raw.badgeText)
    if raw.purchaseVolumeText:
        parts.append(raw.purchaseVolumeText)
    if parts:
        return " · ".join(parts)
    return f"Amazon {marketplace.upper()} search result for '{search_keyword}'."


def _compute_quality_score(headline: str, subheadline: str, image_url: str, rating: float | None, reviews: int | None) -> int:
    score = 62
    if 18 <= len(headline) <= 140:
        score += 12
    if len(subheadline) >= 18:
        score += 8
    if image_url and not image_url.startswith("data:"):
        score += 6
    if rating and rating >= 4.4:
        score += 6
    if reviews and reviews >= 500:
        score += 5
    return min(score, 99)


def _extract_tags(keyword: str, brand: str, ad_type: str, headline: str, is_sponsored: bool | None) -> list[str]:
    candidates = {
        ad_type.lower().replace(" ", "-"),
        keyword.lower().split()[0] if keyword.strip() else "amazon",
    }
    if is_sponsored:
        candidates.add("sponsored")
    lower_h = headline.lower()
    for token in ("eco", "sustainable", "ergonomic", "natural", "rugged", "insulated", "travel", "school", "leakproof"):
        if token in lower_h:
            candidates.add(token)
    if brand:
        candidates.add(brand.lower().split()[0])
    return sorted(candidates)[:5]


def normalize_apify_item(
    raw: RawApifyItem,
    search_keyword: str,
    marketplace: str,
    run_id: str,
    idx: int = 0,
) -> dict[str, Any]:
    """Transform one raw Amazon search JSON record into a normalized ScrapedAd payload."""
    brand = _clean_text(raw.brand, fallback=_infer_brand_from_title(raw.title or raw.headline))[:120]
    raw_headline = raw.headline or raw.title or f"{brand} Featured Offer"
    headline = _clean_text(raw_headline)[:280]
    keyword_clean = _clean_text(raw.searchQuery or raw.keyword or search_keyword, fallback="amazon sponsored")[:160]
    subheadline = _build_subheadline(raw, keyword_clean, marketplace)
    ad_type = _classify_ad_type(raw)

    default_placement = (
        f"Sponsored #{raw.positionOnPage}"
        if raw.isSponsored and raw.positionOnPage
        else (f"Search Rank #{raw.positionOnPage}" if raw.positionOnPage else "Top of Search")
    )
    placement = _clean_text(raw.placement, fallback=default_placement)[:64]
    image_url = raw.imageLarge or raw.imageUrl or raw.thumbnailImage or DEMO_IMAGES[idx % len(DEMO_IMAGES)]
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
        "cta_text": "Shop Store" if ad_type == "Sponsored Brand" else "View on Amazon",
        "search_keyword": keyword_clean,
        "marketplace": marketplace.upper(),
        "placement": placement,
        "image_url": image_url,
        "video_url": raw.videoUrl,
        "landing_url": raw.url,
        "rating": raw.stars,
        "review_count": raw.reviewsCount,
        "price_display": price_display,
        "quality_score": _compute_quality_score(headline, subheadline, image_url, raw.stars, raw.reviewsCount),
        "tags": _extract_tags(keyword_clean, brand, ad_type, headline, raw.isSponsored),
        "apify_run_id": run_id,
        "raw_payload": raw.model_dump(exclude_none=True),
    }


def ingest_raw_items(
    db: Session,
    items: list[RawApifyItem],
    search_keyword: str,
    marketplace: str = "US",
    apify_run_id: str | None = None,
) -> tuple[str, list[ScrapedAd], int]:
    """Clean, deduplicate, and persist search items into the ScrapedAd table."""
    run_id = apify_run_id or f"scan_{uuid4().hex[:10]}"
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
    """Generate realistic demo Amazon search records when no live search token is configured."""
    kw_title = search_keyword.strip().title()
    templates = [
        RawApifyItem(
            asin="B0DF9TRAIL",
            brand="Everleaf Outdoor Gear",
            adType="Sponsored Brand",
            isSponsored=True,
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
            isSponsored=True,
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
            isSponsored=True,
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
            isSponsored=True,
            placement="Top of Search Video",
            headline=f"Trail-Tested {kw_title} for All-Weather Comfort",
            description=f"Hand-finished durability meets ultralight engineering. Shop {search_keyword} bestsellers.",
            imageUrl="/demo/hiking-boot.jpg",
            stars=4.9,
            reviewsCount=612,
            price="$154.50",
            keyword=search_keyword,
        ),
    ]
    return templates[:max_items]


async def run_apify_scrape(
    db: Session,
    search_keyword: str,
    marketplace: str = "US",
    max_items: int = 6,
    use_live_apify: bool | None = None,
) -> tuple[str, str, int, list[ScrapedAd], int]:
    """Run live Amazon search discovery (when token configured) or demo fallback."""
    settings = get_settings()
    should_run_live = bool(settings.apify_api_token) and (use_live_apify is not False)

    if should_run_live:
        actor_slug = settings.apify_amazon_ads_actor_id.replace("/", "~")
        fetch_limit = max(max_items * 3, 25)
        endpoint = (
            f"https://api.apify.com/v2/acts/{actor_slug}/run-sync-get-dataset-items"
            f"?limit={fetch_limit}"
        )
        headers = {
            "Authorization": f"Bearer {settings.apify_api_token}",
            "Content-Type": "application/json",
        }

        if "santamaria-automations" in actor_slug:
            payload: dict[str, Any] = {
                "searchQueries": [search_keyword],
                "country": marketplace.upper(),
                "maxPages": 1,
                "includeSponsored": True,
            }
        else:
            payload = {
                "categoryOrProductUrls": [
                    {"url": f"https://www.amazon.com/s?k={search_keyword.replace(' ', '+')}"}
                ],
                "maxItemsPerStartUrl": fetch_limit,
                "country": marketplace.upper(),
            }

        async with httpx.AsyncClient(timeout=110.0) as client:
            resp = await client.post(endpoint, headers=headers, json=payload)
            resp.raise_for_status()
            raw_list = resp.json()

        parsed = [RawApifyItem.model_validate(item) for item in raw_list if isinstance(item, dict)]
        # Prioritize sponsored placements first, then highest-ranking SERP results
        parsed.sort(key=lambda x: (not bool(x.isSponsored), x.positionOnPage or 999))
        selected = parsed[:max_items]

        run_id, inserted, skipped = ingest_raw_items(
            db, selected, search_keyword=search_keyword, marketplace=marketplace
        )
        return run_id, "live_search", len(selected), inserted, skipped

    simulated = _build_simulated_apify_items(search_keyword, max_items)
    run_id, inserted, skipped = ingest_raw_items(
        db, simulated, search_keyword=search_keyword, marketplace=marketplace
    )
    return run_id, "demo_search", len(simulated), inserted, skipped


MARKETPLACE_COUNTRY_NAMES = {
    "US": "United States",
    "UK": "United Kingdom",
    "CA": "Canada",
    "DE": "Germany (Deutschland)",
    "JP": "United States",
}


async def run_live_video_pull(
    db: Session,
    asins: list[str],
    search_keyword: str = "insulated water bottle",
    marketplace: str = "US",
    max_reviews_scan: int = 35,
) -> tuple[str, str, int, list[ScrapedAd], int]:
    """Pull actual playable Amazon MP4 videos for target ASINs via Apify media extractor."""
    settings = get_settings()
    clean_asins = [a.strip().upper() for a in asins if a.strip()][:4]
    if not clean_asins:
        clean_asins = ["B0D8J2ZB8P", "B0BZYCJK89"]

    if not settings.apify_api_token:
        return f"vid_demo_{uuid4().hex[:8]}", "demo_search", 0, [], 0

    endpoint = (
        "https://api.apify.com/v2/acts/"
        "delicious_zebu~amazon-reviews-scraper-with-advanced-filters/"
        f"run-sync-get-dataset-items?limit={max_reviews_scan * len(clean_asins)}"
    )
    headers = {
        "Authorization": f"Bearer {settings.apify_api_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "ASIN_or_URL": clean_asins,
        "country": MARKETPLACE_COUNTRY_NAMES.get(marketplace.upper(), "United States"),
        "max_reviews": max_reviews_scan,
        "filter_by_mediaType": ["media_reviews_only"],
    }

    async with httpx.AsyncClient(timeout=115.0) as client:
        resp = await client.post(endpoint, headers=headers, json=payload)
        resp.raise_for_status()
        raw_list = resp.json()

    video_items: list[RawApifyItem] = []
    seen_urls: set[str] = set()
    for row in raw_list:
        if not isinstance(row, dict):
            continue
        videos = row.get("Videos") or []
        if not videos:
            continue
        for vid_url in videos:
            if not isinstance(vid_url, str) or not vid_url.startswith("http") or vid_url in seen_urls:
                continue
            seen_urls.add(vid_url)
            images = row.get("Images") or []
            thumb = images[0] if images else "/demo/green-bottle.jpg"
            brand = row.get("Brand") or _infer_brand_from_title(row.get("ProductTitle"))
            review_title = _clean_text(row.get("ReviewTitle"), fallback=f"{brand} Product Video Demo")
            review_body = _clean_text(row.get("ReviewContent"), fallback=row.get("ProductTitle") or "")[:240]
            asin = row.get("ASIN") or clean_asins[0]
            video_items.append(
                RawApifyItem(
                    asin=asin,
                    brand=brand,
                    adType="Sponsored Products Video",
                    isSponsored=True,
                    placement="Live Amazon MP4 Video",
                    headline=f"{brand} Video: {review_title}"[:120],
                    description=f"Playable Amazon MP4 clip ({asin}) · {review_body}",
                    imageUrl=thumb,
                    videoUrl=vid_url,
                    url=row.get("ProductLink") or f"https://www.amazon.com/dp/{asin}",
                    stars=float(row["AverageRating"]) if row.get("AverageRating") else 4.5,
                    reviewsCount=int(row["TotalRatings"]) if row.get("TotalRatings") else 1000,
                    keyword=search_keyword,
                )
            )

    run_id, inserted, skipped = ingest_raw_items(
        db, video_items, search_keyword=search_keyword, marketplace=marketplace
    )
    return run_id, "live_search", len(video_items), inserted, skipped
