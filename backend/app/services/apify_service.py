"""Amazon Ads search discovery and data cleaning/normalization pipeline.

Internally wraps `molded_mountainpass/amazon-ads-scraper` (with `saveHtml: true`)
to pull real Amazon Sponsored Brands Headline Banners (including `al-*` custom
lifestyle banner images), Sponsored Brands Videos (`productVideoOptimized.mp4`
streams from Amazon's Asset Library CDN), and Sponsored Products — while keeping
the public UI completely white-labeled as AdFlight Live Discovery.
"""

from __future__ import annotations

from datetime import datetime, timezone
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
ASIN_RE = re.compile(r"\b(B0[A-Z0-9]{8})\b")
SBV_MP4_RE = re.compile(
    r"https://m\.media-amazon\.com/images/S/al-[^\"'\\\s&;]+/productVideoOptimized\.mp4"
)
SB_BANNER_IMG_RE = re.compile(
    r"https://m\.media-amazon\.com/images/S/al-[^\"'\\\s&;]+(?:_SX920_|_CR0,)[^\"'\\\s&;]+\.(?:jpg|jpeg|png|webp)"
)
PROD_IMG_RE = re.compile(
    r"https://m\.media-amazon\.com/images/I/[^\"'\\\s&;]+\.(?:jpg|jpeg|png|webp)"
)
STORE_URL_RE = re.compile(r"/stores/[^\"'\\\s&;<>]+")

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


NON_BRAND_WORDS = {
    "waterproof", "reusable", "cast", "explore", "gear", "shop", "discover",
    "trust", "shower", "best", "new", "insulated", "adult", "kids", "portable",
    "heavy", "duty", "premium", "ultra", "pro", "all", "live", "sponsored", "video",
}


def _infer_brand_from_title(title: str | None) -> str:
    """Extract leading brand name from an Amazon product/ad title when brand field is null."""
    clean = _clean_text(title)
    clean = re.sub(r"^(?:Brand Banner|Video Ad)\s*:\s*", "", clean, flags=re.IGNORECASE).strip()
    if not clean:
        return "Amazon Brand"
    words = clean.split()
    # Handle patterns like "Explore Zoyehoo" or "Gear up with Maelstrom"
    if len(words) >= 2 and words[0].lower() in {"explore", "shop", "discover", "try", "meet"}:
        cand = re.sub(r"[^A-Za-z0-9&'\-üÜöÖäÄéÉ]", "", words[1])
        if cand and cand.lower() not in NON_BRAND_WORDS:
            return cand[:60]
    if len(words) >= 2 and words[1][0:1].isupper() and not any(ch.isdigit() for ch in words[1]) and len(words[0]) <= 8:
        candidate = f"{words[0]} {words[1]}"
        if candidate.lower() in {"hydro flask", "simple modern", "iron flask", "frost buddy", "thermo flask", "yeti rambler", "water buffalo"}:
            return candidate
    first = re.sub(r"[^A-Za-z0-9&'\-üÜöÖäÄéÉ]", "", words[0])
    if not first or first.lower() in NON_BRAND_WORDS:
        return "Sponsored Brand"
    return first[:60]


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
    if not text or text.upper() == "N/A":
        return None
    return text


def _safe_float(val: Any) -> float | None:
    if val is None or str(val).strip().upper() == "N/A":
        return None
    try:
        return float(val)
    except Exception:
        return None


def _safe_int(val: Any) -> int | None:
    if val is None or str(val).strip().upper() == "N/A":
        return None
    try:
        return int(str(val).replace(",", "").strip())
    except Exception:
        return None


def _classify_ad_type(raw: RawApifyItem) -> str:
    hint = f"{raw.adType or ''} {raw.placement or ''}".lower()
    if "video" in hint and "product" in hint:
        return "Sponsored Products Video"
    if "video" in hint or raw.videoUrl:
        return "Sponsored Brands Video"
    if "brand" in hint or "banner" in hint or "headline" in hint:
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
    if raw.videoUrl:
        parts.append("Live Amazon SBV MP4")
    if raw.placement:
        parts.append(raw.placement)
    elif raw.isSponsored:
        parts.append("Sponsored Placement")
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
    return f"Amazon {marketplace.upper()} sponsored placement for '{search_keyword}'."


def _compute_quality_score(
    headline: str, subheadline: str, image_url: str, rating: float | None, reviews: int | None, has_video: bool
) -> int:
    score = 68 if has_video else 64
    if 15 <= len(headline) <= 95:
        score += 12
    if len(subheadline) >= 18:
        score += 6
    if image_url and image_url.startswith("https://m.media-amazon.com"):
        score += 6
    if rating and rating >= 4.4:
        score += 4
    if reviews and reviews >= 500:
        score += 3
    return min(score, 99)


def _extract_tags(keyword: str, brand: str, ad_type: str, headline: str, has_video: bool) -> list[str]:
    candidates = {
        ad_type.lower().replace(" ", "-"),
        keyword.lower().split()[0] if keyword.strip() else "amazon",
    }
    if has_video:
        candidates.add("live-sbv-mp4")
    lower_h = headline.lower()
    for token in ("eco", "sustainable", "ergonomic", "leakproof", "insulated", "travel", "school", "hydration"):
        if token in lower_h:
            candidates.add(token)
    if brand:
        candidates.add(brand.lower().split()[0])
    return sorted(candidates)[:5]


def _infer_learned_hook_pattern(ad_type: str, headline: str, has_video: bool) -> str:
    """Classify structured creative pattern for SQL cross-client learning."""
    h = (headline or "").lower()
    if has_video or "video" in (ad_type or "").lower():
        if any(w in h for w in ("waterproof", "leakproof", "absorb", "shower", "spill", "pour", "seal", "dry")):
            return "0-3s Liquid / Physical Proof Video"
        if any(w in h for w in ("easy", "hand", "self", "non scratch", "reusable", "slip", "ergonomic")):
            return "Hands-On Tactile Demo Video"
        return "Muted-Autoplay Benefit Hook Video"
    if "brand" in (ad_type or "").lower():
        if any(w in h for w in ("pack", "count", "variety", "set", "piece")):
            return "Multi-Pack Value Story Banner"
        return "1200x628 Zero-Text Lifestyle Banner"
    return "High-Review Social Proof Product Card"


def normalize_apify_item(
    raw: RawApifyItem,
    search_keyword: str,
    marketplace: str,
    run_id: str,
    idx: int = 0,
) -> dict[str, Any]:
    """Transform one raw Amazon ad record into a normalized ScrapedAd payload."""
    brand = _clean_text(raw.brand, fallback=_infer_brand_from_title(raw.title or raw.headline))[:120]
    raw_headline = raw.headline or raw.title or f"{brand} Featured Offer"
    raw_headline = re.sub(r"^(?:Brand Banner|Video Ad)\s*:\s*", "", raw_headline, flags=re.IGNORECASE).strip()
    headline = _clean_text(raw_headline)[:280]
    keyword_clean = _clean_text(raw.searchQuery or raw.keyword or search_keyword, fallback="amazon sponsored")[:160]
    subheadline = _build_subheadline(raw, keyword_clean, marketplace)
    ad_type = _classify_ad_type(raw)

    default_placement = (
        "Sponsored Brands Video"
        if ad_type == "Sponsored Brands Video"
        else ("Top of Search Brand Banner" if ad_type == "Sponsored Brand" else "Sponsored Placement")
    )
    placement = _clean_text(raw.placement, fallback=default_placement)[:64]
    image_url = raw.imageLarge or raw.imageUrl or raw.thumbnailImage or DEMO_IMAGES[idx % len(DEMO_IMAGES)]
    price_display = _normalize_price(raw.price)

    clean_asin = None
    if raw.asin:
        m = ASIN_RE.search(raw.asin)
        clean_asin = m.group(1) if m else raw.asin.strip()[:20]

    dedup_basis = f"{marketplace.upper()}|{ad_type}|{brand.lower()}|{headline.lower()}|{clean_asin or ''}|{raw.videoUrl or ''}"
    dedup_hash = hashlib.sha256(dedup_basis.encode("utf-8")).hexdigest()

    fallback_serp_url = f"https://www.amazon.com/s?k={keyword_clean.replace(' ', '+')}"
    resolved_landing = (
        raw.url
        or (f"https://www.amazon.com/dp/{clean_asin}" if clean_asin and clean_asin.startswith("B0") else fallback_serp_url)
    )

    return {
        "dedup_hash": dedup_hash,
        "asin": clean_asin,
        "ad_type": ad_type,
        "brand_name": brand,
        "headline": headline,
        "subheadline": subheadline,
        "cta_text": "Shop Store" if "Brand" in ad_type else "View on Amazon",
        "search_keyword": keyword_clean,
        "marketplace": marketplace.upper(),
        "placement": placement,
        "image_url": image_url,
        "video_url": raw.videoUrl,
        "landing_url": resolved_landing,
        "rating": _safe_float(raw.stars),
        "review_count": _safe_int(raw.reviewsCount),
        "price_display": price_display,
        "quality_score": _compute_quality_score(
            headline, subheadline, image_url, _safe_float(raw.stars), _safe_int(raw.reviewsCount), bool(raw.videoUrl)
        ),
        "tags": _extract_tags(keyword_clean, brand, ad_type, headline, bool(raw.videoUrl)),
        "apify_run_id": run_id,
        "raw_payload": raw.model_dump(exclude_none=True),
        "learned_hook_pattern": _infer_learned_hook_pattern(ad_type, headline, bool(raw.videoUrl)),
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
    seen_hashes: set[str] = set()

    for idx, raw in enumerate(items):
        normalized = normalize_apify_item(raw, search_keyword, marketplace, run_id, idx=idx)
        d_hash = normalized["dedup_hash"]
        if d_hash in seen_hashes:
            skipped += 1
            continue
        existing = (
            db.query(ScrapedAd)
            .filter(ScrapedAd.dedup_hash == d_hash)
            .first()
        )
        if existing:
            # Compounding SQL learning: increment longevity sighting count & enrich missing telemetry
            existing.sighting_count = (existing.sighting_count or 1) + 1
            existing.last_seen_at = datetime.now(timezone.utc)
            if normalized.get("video_url") and not existing.video_url:
                existing.video_url = normalized["video_url"]
            if normalized.get("rating") is not None and existing.rating is None:
                existing.rating = normalized["rating"]
            if normalized.get("review_count") is not None and existing.review_count is None:
                existing.review_count = normalized["review_count"]
            seen_hashes.add(d_hash)
            skipped += 1
            continue
        seen_hashes.add(d_hash)
        ad = ScrapedAd(**normalized)
        db.add(ad)
        inserted.append(ad)

    db.commit()
    for ad in inserted:
        db.refresh(ad)

    return run_id, inserted, skipped


def _extract_media_from_serp_html(html: str) -> tuple[dict[str, str], list[str], list[str], dict[str, str]]:
    """Parse saved Amazon SERP HTML for genuine Sponsored Brands Video MP4s and Brand Banner images.

    Returns:
      - asin_to_video: mapping of ASIN -> productVideoOptimized.mp4 URL
      - all_videos: ordered unique list of all SBV MP4 URLs found
      - banner_images: ordered unique list of wide `al-*` Sponsored Brands banner images
      - asin_to_img: mapping of ASIN -> product thumbnail image URL
    """
    all_videos: list[str] = []
    seen_v: set[str] = set()
    asin_to_video: dict[str, str] = {}

    for m in SBV_MP4_RE.finditer(html):
        url = m.group(0)
        if url not in seen_v:
            seen_v.add(url)
            all_videos.append(url)
        start = max(0, m.start() - 2500)
        end = min(len(html), m.end() + 4000)
        snippet = html[start:end]
        for asin in ASIN_RE.findall(snippet):
            asin_to_video.setdefault(asin, url)

    banner_images: list[str] = []
    seen_b: set[str] = set()
    for m in SB_BANNER_IMG_RE.finditer(html):
        url = m.group(0)
        if "_SX920_" in url or "1920,1005" in url or "3200,1676" in url or "1500,798" in url:
            if url not in seen_b:
                seen_b.add(url)
                banner_images.append(url)
    # Fallback to any al-* banner images if none matched high-res patterns
    if not banner_images:
        for m in SB_BANNER_IMG_RE.finditer(html):
            url = m.group(0)
            if url not in seen_b:
                seen_b.add(url)
                banner_images.append(url)

    asin_to_img: dict[str, str] = {}
    for asin_match in ASIN_RE.finditer(html):
        asin = asin_match.group(1)
        if asin in asin_to_img:
            continue
        window = html[max(0, asin_match.start() - 400) : min(len(html), asin_match.end() + 1200)]
        img_m = PROD_IMG_RE.search(window)
        if img_m:
            asin_to_img[asin] = img_m.group(0)

    store_urls: list[str] = []
    seen_s: set[str] = set()
    for sm in STORE_URL_RE.finditer(html):
        path = sm.group(0).split("?")[0]
        full = f"https://www.amazon.com{path}"
        if full not in seen_s and "/page/" in path or path.count("/") >= 2:
            if full not in seen_s:
                seen_s.add(full)
                store_urls.append(full)

    return asin_to_video, all_videos, banner_images, asin_to_img, store_urls


def _parse_molded_mountainpass_items(
    raw_list: list[dict[str, Any]],
    search_keyword: str,
    asin_to_video: dict[str, str],
    all_videos: list[str],
    banner_images: list[str],
    asin_to_img: dict[str, str],
    store_urls: list[str] | None = None,
) -> list[RawApifyItem]:
    """Convert molded_mountainpass/amazon-ads-scraper rows + HTML media into clean RawApifyItems."""
    out: list[RawApifyItem] = []
    used_videos: set[str] = set()
    banner_idx = 0
    video_fallback_idx = 0
    store_urls = store_urls or []

    for row in raw_list:
        if not isinstance(row, dict):
            continue
        placement = str(row.get("adPlacement") or "")
        raw_title = str(row.get("title") or "").strip()
        raw_asin_field = str(row.get("asin") or "").strip()
        page_num = row.get("page") or 1

        # Extract brand & ASIN cleanly
        brand: str | None = None
        asin_clean: str | None = None
        if raw_asin_field.lower().startswith("brand storefront:"):
            brand = raw_asin_field.split(":", 1)[1].strip()
        elif raw_asin_field.lower().startswith("featured asins:"):
            found = ASIN_RE.findall(raw_asin_field)
            asin_clean = found[0] if found else None
        else:
            found = ASIN_RE.findall(raw_asin_field)
            asin_clean = found[0] if found else (raw_asin_field[:20] if raw_asin_field else None)

        if not brand:
            brand = _infer_brand_from_title(raw_title)

        is_video_row = "video" in placement.lower() or raw_title.lower().startswith("video ad:")
        is_banner_row = "banner" in placement.lower() or raw_title.lower().startswith("brand banner:")

        video_url: str | None = None
        image_url: str | None = None

        if is_video_row:
            if asin_clean and asin_clean in asin_to_video:
                video_url = asin_to_video[asin_clean]
            elif video_fallback_idx < len(all_videos):
                video_url = all_videos[video_fallback_idx]
                video_fallback_idx += 1
            if video_url:
                used_videos.add(video_url)
            image_url = (asin_to_img.get(asin_clean) if asin_clean else None) or (
                banner_images[banner_idx % len(banner_images)] if banner_images else "/demo/alpine-peaks.jpg"
            )
            ad_type = "Sponsored Brands Video"
            desc = (
                f"Live Sponsored Brands Video on Amazon Page {page_num} for '{search_keyword}'."
                + (f" Featured ASIN: {asin_clean}." if asin_clean else "")
            )
        elif is_banner_row:
            ad_type = "Sponsored Brand"
            image_url = (
                banner_images[banner_idx % len(banner_images)]
                if banner_images
                else (asin_to_img.get(asin_clean) if asin_clean else "/demo/everleaf-backpack.jpg")
            )
            banner_idx += 1
            desc = (
                f"Live Sponsored Brands Headline Banner on Amazon Page {page_num} · {raw_asin_field}"
                if raw_asin_field
                else f"Live Sponsored Brands Headline Banner on Amazon Page {page_num}."
            )
        else:
            ad_type = "Sponsored Products"
            image_url = (asin_to_img.get(asin_clean) if asin_clean else None) or "/demo/green-bottle.jpg"
            desc = f"Live Sponsored Products Ad on Amazon Page {page_num} ({placement or 'SERP'})."

        matched_store = next(
            (u for u in store_urls if brand and re.sub(r"[^a-z0-9]", "", brand.lower()) in re.sub(r"[^a-z0-9]", "", u.lower())),
            None,
        )
        landing_url = (
            matched_store
            or (f"https://www.amazon.com/dp/{asin_clean}" if asin_clean and asin_clean.startswith("B0") else None)
            or f"https://www.amazon.com/s?k={search_keyword.replace(' ', '+')}"
        )

        out.append(
            RawApifyItem(
                asin=asin_clean,
                brand=brand,
                adType=ad_type,
                isSponsored=True,
                placement=f"{placement} (Page {page_num})" if placement else f"Amazon Page {page_num}",
                headline=raw_title,
                description=desc,
                imageUrl=image_url,
                videoUrl=video_url,
                url=landing_url,
                price=row.get("price"),
                stars=_safe_float(row.get("rating")),
                reviewsCount=_safe_int(row.get("reviewsCount")),
                keyword=row.get("keyword") or search_keyword,
            )
        )

    # Also include any additional authentic SBV MP4 streams found in HTML that weren't attached to a dataset row
    for vid_url in all_videos:
        if vid_url in used_videos:
            continue
        matched_asin = next((a for a, v in asin_to_video.items() if v == vid_url), None)
        out.insert(
            0,
            RawApifyItem(
                asin=matched_asin,
                brand=f"Amazon Brand ({matched_asin})" if matched_asin else "Sponsored Brand",
                adType="Sponsored Brands Video",
                isSponsored=True,
                placement="Top-of-Search Sponsored Brands Video",
                headline=f"Live Sponsored Brands Video for '{search_keyword.title()}'",
                description=f"Authentic Amazon Asset Library SBV stream captured live on Page 1 for '{search_keyword}'.",
                imageUrl=(asin_to_img.get(matched_asin) if matched_asin else None)
                or (banner_images[0] if banner_images else "/demo/alpine-peaks.jpg"),
                videoUrl=vid_url,
                keyword=search_keyword,
            ),
        )

    return out


def _build_simulated_apify_items(search_keyword: str, max_items: int) -> list[RawApifyItem]:
    """Generate realistic demo Amazon Sponsored Brand & Video records when no live token is set."""
    kw_title = search_keyword.strip().title()
    templates = [
        RawApifyItem(
            asin="B0FXJ262JP",
            brand="BrüMate",
            adType="Sponsored Brands Video",
            isSponsored=True,
            placement="Sponsored Video Row Ad (Page 1)",
            headline=f"BrüMate {kw_title}: 100% Leakproof Covered Straw",
            description=f"Demo Sponsored Brands Video for '{search_keyword}'.",
            imageUrl="/demo/green-bottle.jpg",
            videoUrl="https://m.media-amazon.com/images/S/al-na-9d5791cf-3faf/3c6f60b9-03f5-4631-b87a-1c9f6625428d.mp4/productVideoOptimized.mp4",
            stars=4.7,
            reviewsCount=1840,
            price="$34.99",
            keyword=search_keyword,
        ),
        RawApifyItem(
            asin="B0DF9TRAIL",
            brand="Everleaf Outdoor Gear",
            adType="Sponsored Brand",
            isSponsored=True,
            placement="Headline Brand Banner (Page 1)",
            headline=f"{kw_title}: Built for Every Ridge.",
            description=f"Recycled weatherproof fabrics tested for endurance. Discover the {search_keyword} lineup.",
            imageUrl="/demo/everleaf-backpack.jpg",
            stars=4.8,
            reviewsCount=1842,
            price="$129.00",
            keyword=search_keyword,
        ),
        RawApifyItem(
            asin="B0CX4DESK9",
            brand="Nexora Workspace",
            adType="Sponsored Display",
            isSponsored=True,
            placement="Product Detail Sidebar",
            headline=f"Upgrade Your {kw_title} Setup Today.",
            description=f"Precision-engineered design with lifetime warranty support for {search_keyword}.",
            imageUrl="/demo/nexora-desk.jpg",
            stars=4.7,
            reviewsCount=934,
            price="$189.99",
            keyword=search_keyword,
        ),
    ]
    return templates[:max_items]


MARKETPLACE_DOMAIN_MAP = {
    "US": "amazon.com",
    "UK": "amazon.co.uk",
    "DE": "amazon.de",
    "CA": "amazon.ca",
    "JP": "amazon.co.jp",
}


async def _enrich_asins_via_apify(
    asins: list[str],
    marketplace: str,
    headers: dict[str, str],
) -> dict[str, dict[str, Any]]:
    """Fetch true brand, rating, review count, price & monthly volume for scraped ASINs."""
    unique_asins = list(dict.fromkeys(a for a in asins if a and a.startswith("B0")))[:25]
    if not unique_asins:
        return {}
    domain = MARKETPLACE_DOMAIN_MAP.get(marketplace.upper(), "amazon.com")
    url = f"https://api.apify.com/v2/acts/alfalfa~amazon-product-scraper/run-sync-get-dataset-items?limit={len(unique_asins)}"
    payload = {
        "asins": unique_asins,
        "domain": domain,
        "scrapeDetails": True,
        "maxItems": len(unique_asins),
    }
    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            if not resp.is_success:
                return {}
            rows = resp.json()
        enriched: dict[str, dict[str, Any]] = {}
        for row in rows:
            if isinstance(row, dict) and row.get("asin"):
                enriched[str(row["asin"]).upper()] = row
        return enriched
    except Exception:
        return {}


async def run_apify_scrape(
    db: Session,
    search_keyword: str,
    marketplace: str = "US",
    max_items: int = 25,
    use_live_apify: bool | None = None,
    max_pages: int = 2,
    search_keywords: list[str] | None = None,
) -> tuple[str, str, int, list[ScrapedAd], int]:
    """Run live Amazon Sponsored Brands, Video & Product Ads discovery (or demo fallback).

    Supports multi-keyword batching (`search_keywords`) and multi-page pagination
    (`max_pages=2..3`) in a single Apify run to collect 20-30+ competitor ads
    and multiple live SBV MP4 streams cleanly.
    """
    settings = get_settings()
    should_run_live = bool(settings.apify_api_token) and (use_live_apify is not False)
    query_list = [k.strip() for k in (search_keywords or [search_keyword]) if k and k.strip()][:3]
    if not query_list:
        query_list = [search_keyword]
    pages_to_scan = max(1, min(5, max_pages))

    if should_run_live:
        actor_slug = settings.apify_amazon_ads_actor_id.replace("/", "~")
        headers = {
            "Authorization": f"Bearer {settings.apify_api_token}",
            "Content-Type": "application/json",
        }

        if "molded_mountainpass" in actor_slug:
            # Start batched run with saveHtml=true so we capture BOTH structured SB/SBV rows AND real MP4/banner URLs across pages!
            run_url = f"https://api.apify.com/v2/acts/{actor_slug}/runs?waitForFinish=180"
            payload = {
                "searchQueries": query_list,
                "country": marketplace.upper(),
                "maxPages": pages_to_scan,
                "scrapeMode": "ads",
                "saveHtml": True,
            }
            async with httpx.AsyncClient(timeout=195.0) as client:
                run_resp = await client.post(run_url, headers=headers, json=payload)
                run_resp.raise_for_status()
                run_data = run_resp.json().get("data", {})
                ds_id = run_data.get("defaultDatasetId")
                kv_id = run_data.get("defaultKeyValueStoreId")
                apify_run_id = run_data.get("id") or f"sbv_{uuid4().hex[:8]}"

                raw_list: list[dict[str, Any]] = []
                if ds_id:
                    ds_resp = await client.get(
                        f"https://api.apify.com/v2/datasets/{ds_id}/items?limit=150",
                        headers=headers,
                    )
                    if ds_resp.is_success:
                        raw_list = ds_resp.json()

                asin_to_video: dict[str, str] = {}
                all_videos: list[str] = []
                banner_images: list[str] = []
                asin_to_img: dict[str, str] = {}
                store_urls: list[str] = []

                if kv_id:
                    kv_keys_resp = await client.get(
                        f"https://api.apify.com/v2/key-value-stores/{kv_id}/keys",
                        headers=headers,
                    )
                    if kv_keys_resp.is_success:
                        keys = [k.get("key", "") for k in kv_keys_resp.json().get("data", {}).get("items", [])]
                        html_keys = [k for k in keys if k.startswith("html-")]
                        for hk in html_keys[:8]:
                            h_resp = await client.get(
                                f"https://api.apify.com/v2/key-value-stores/{kv_id}/records/{hk}",
                                headers=headers,
                            )
                            if h_resp.is_success:
                                a2v, av, bi, a2i, s_urls = _extract_media_from_serp_html(h_resp.text)
                                asin_to_video.update(a2v)
                                for v in av:
                                    if v not in all_videos:
                                        all_videos.append(v)
                                for b in bi:
                                    if b not in banner_images:
                                        banner_images.append(b)
                                asin_to_img.update(a2i)
                                for su in s_urls:
                                    if su not in store_urls:
                                        store_urls.append(su)

            parsed = _parse_molded_mountainpass_items(
                raw_list, search_keyword, asin_to_video, all_videos, banner_images, asin_to_img, store_urls
            )
            # Enrich true Amazon brand, star rating, review count, monthly sales volume & high-res thumbnail
            asin_details = await _enrich_asins_via_apify(
                [p.asin for p in parsed if p.asin], marketplace, headers
            )
            for item in parsed:
                if item.asin and item.asin.upper() in asin_details:
                    info = asin_details[item.asin.upper()]
                    if info.get("brand"):
                        item.brand = str(info["brand"]).strip()
                    if info.get("stars") is not None:
                        item.stars = _safe_float(info.get("stars"))
                    if info.get("reviewsCount") is not None:
                        item.reviewsCount = _safe_int(info.get("reviewsCount"))
                    if info.get("price") and not _normalize_price(item.price):
                        item.price = info["price"]
                    if info.get("monthlyPurchaseVolume"):
                        item.purchaseVolumeText = str(info["monthlyPurchaseVolume"])
                        if item.description and item.purchaseVolumeText not in item.description:
                            item.description = f"{item.description} · {item.purchaseVolumeText}"
                    if info.get("thumbnailImage") and (not item.imageUrl or item.imageUrl.startswith("/demo/")):
                        item.imageUrl = str(info["thumbnailImage"])

            # Prioritize Sponsored Brands Video MP4s first, then Headline Brand Banners
            parsed.sort(key=lambda x: (not bool(x.videoUrl), x.adType != "Sponsored Brands Video", x.adType != "Sponsored Brand"))
            selected = parsed[:max_items]
            run_id, inserted, skipped = ingest_raw_items(
                db, selected, search_keyword=search_keyword, marketplace=marketplace, apify_run_id=apify_run_id
            )
            return run_id, "live_search", len(selected), inserted, skipped

        # Fallback path for other search actors
        fetch_limit = max(max_items * 3, 60)
        endpoint = f"https://api.apify.com/v2/acts/{actor_slug}/run-sync-get-dataset-items?limit={fetch_limit}"
        payload = {
            "searchQueries": query_list,
            "country": marketplace.upper(),
            "maxPages": pages_to_scan,
            "includeSponsored": True,
        }
        async with httpx.AsyncClient(timeout=110.0) as client:
            resp = await client.post(endpoint, headers=headers, json=payload)
            resp.raise_for_status()
            raw_list = resp.json()

        parsed = [RawApifyItem.model_validate(item) for item in raw_list if isinstance(item, dict)]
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


async def run_live_video_pull(
    db: Session,
    asins: list[str],
    search_keyword: str = "insulated water bottle",
    marketplace: str = "US",
    max_reviews_scan: int = 35,
) -> tuple[str, str, int, list[ScrapedAd], int]:
    """Pull authentic live Sponsored Brands Videos & Banners for a search keyword."""
    return await run_apify_scrape(
        db=db,
        search_keyword=search_keyword,
        marketplace=marketplace,
        max_items=25,
        max_pages=2,
        use_live_apify=True,
    )
