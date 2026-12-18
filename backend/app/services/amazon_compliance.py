"""Amazon Sponsored Ads creative specifications & automated pre-moderation engine.

Encodes official Amazon Ads guidelines for:
- Sponsored Brands (Product Collection / Store Spotlight)
- Sponsored Display (Custom Image & Video / Responsive eCommerce)
- Sponsored Brands Video (SBV)
- Sponsored Products Video (Multi-Video / One Feature per Video update)
"""

from __future__ import annotations

import re
from typing import Any

PROHIBITED_CLAIM_PATTERNS: list[tuple[str, str]] = [
    (r"\bbest\s*seller\b", "Unsubstantiated 'Best Seller' claim is prohibited in Amazon ad copy."),
    (r"\b#1\b|\bnumber\s*one\b", "Superlative '#1' claims require explicit third-party substantiation and often trigger rejection."),
    (r"\bcheapest\b|\blowest\s+price\b", "Price-superlative claims ('cheapest', 'lowest price') are prohibited."),
    (r"\bsale\s+ends?\b|\blimited\s+time\b|\bon\s+sale\s+today\b|\bhurry\b", "Time-sensitive promotional urgency is prohibited in persistent Sponsored Ads copy."),
    (r"\bfree\s+shipping\b|\bprime\s+delivery\b", "Do not reference shipping/Prime in custom copy; Amazon renders badges dynamically."),
    (r"!{2,}|\?{2,}", "Excessive punctuation ('!!' or '??') triggers Amazon creative moderation rejection."),
]

EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002702-\U000027B0"
    "]+",
    flags=re.UNICODE,
)

AMAZON_FORMAT_SPECS: dict[str, dict[str, Any]] = {
    "Sponsored Brand": {
        "ad_type": "Sponsored Brand",
        "headline_max_chars": 50,
        "headline_max_chars_jp": 25,
        "image_min_dimensions": "1200x628 px (1.91:1 landscape)",
        "image_max_mb": 5,
        "logo_min_dimensions": "400x400 px (1:1 square, <=1 MB, white/transparent bg)",
        "hard_rules": [
            "Headline max 50 chars (25 chars JP), no ALL CAPS, no unsubstantiated superlatives or urgency.",
            "Custom image MUST contain ZERO embedded text, logos, badges, watermarks, borders, or collages.",
            "Show single hero product in realistic lifestyle context with strong mobile contrast.",
            "Brand logo must match actual brand/packaging — never upload an ASIN product crop as logo.",
        ],
        "datadoe_endpoint": "POST /sb/v4/ads (after Creative Asset Library registration)",
    },
    "Sponsored Display": {
        "ad_type": "Sponsored Display",
        "headline_max_chars": 50,
        "headline_max_chars_jp": 25,
        "image_min_dimensions": "1200x628 px (1.91:1, >=72 DPI)",
        "image_max_mb": 5,
        "video_specs": "1920x1080 (16:9 or 9:16), MP4 H.264, <=500 MB, 6s-3m (<=15s recommended), muted autoplay",
        "hard_rules": [
            "Zero embedded text, slogans, logos, or fake CTA buttons on custom images (Amazon injects price/Prime/stars natively).",
            "Upper-funnel audiences: lifestyle problem-solving visual; Retargeting: crisp tactile hero detail.",
            "SD Video: front-load hook in first 3-5 seconds, zero letterboxing, never bake in reviews, stars, or prices.",
        ],
        "datadoe_endpoint": "POST /sd/creatives (after Creative Asset Library registration)",
    },
    "Sponsored Brands Video": {
        "ad_type": "Sponsored Brands Video",
        "headline_max_chars": 50,
        "headline_max_chars_jp": 25,
        "video_specs": "1920x1080 recommended (min 1280x720), 16:9 or 9:16, MP4/MOV, <=500 MB, 6-45s (15-30s optimal)",
        "hard_rules": [
            "Autoplays muted — require clear visual storytelling + crisp legible on-screen captions.",
            "Show product in action within the first 3 seconds before any brand logo transition.",
            "No static slideshows, no letterboxing, no fake UI buttons, no unverified claims.",
            "Tag and disclose synthetic/AI-generated human models per Amazon policy.",
        ],
        "datadoe_endpoint": "POST /sb/v4/ads/brandVideo (via videoAssetIds)",
    },
    "Sponsored Products Video": {
        "ad_type": "Sponsored Products Video",
        "headline_max_chars": 50,
        "headline_max_chars_jp": 25,
        "max_videos_per_asin": 5,
        "dynamic_display_slots": 3,
        "video_specs": "1920x1080 rec, 16:9 or 9:16, MP4/MOV, <=500 MB, min 6s, AUDIO STRIPPED on upload",
        "filename_convention": "ASIN_<ASIN>_<Feature-Slug>.mp4",
        "hard_rules": [
            "One unique product feature per video (upload 1-5 feature videos per ASIN; Amazon serves up to 3 contextually).",
            "Audio is stripped on upload — visual demonstration must be 100% self-explanatory silently.",
            "Physical product must occupy >=50% of the video frame for mobile thumbnail clarity.",
            "STRICTLY NO static image slideshows, NO bare 360-degree spins, NO emojis, NO external logos, NO time-sensitive promos.",
            "Mandatory disclosure tagging if hyper-realistic synthetic/AI humans appear in the clip.",
        ],
        "datadoe_endpoint": "POST /sp/video (via DataDoe ASIN multi-video asset package)",
    },
    "Sponsored Products": {
        "ad_type": "Sponsored Products",
        "headline_max_chars": 50,
        "headline_max_chars_jp": 25,
        "image_min_dimensions": "Pulled from ASIN PDP (1000x1000+ px pure white main image)",
        "hard_rules": [
            "Sponsored Products image ads pull directly from the ASIN listing; pair with Sponsored Products Video (1-5 feature clips per ASIN) for rich SERP placement.",
        ],
        "datadoe_endpoint": "POST /sp/productAds",
    },
}


def build_sp_video_filename(asin: str | None, feature_focus: str | None) -> str:
    """Build Amazon-compliant multi-video filename: ASIN_<ASIN>_<Feature-Slug>.mp4."""
    clean_asin = re.sub(r"[^A-Za-z0-9]", "", (asin or "B000000001").upper())[:12] or "B000000001"
    raw_slug = (feature_focus or "Product-in-use").strip()
    slug = re.sub(r"[^A-Za-z0-9]+", "-", raw_slug).strip("-")[:36] or "Product-in-use"
    return f"ASIN_{clean_asin}_{slug}.mp4"


def evaluate_creative_compliance(
    ad_type: str,
    headline: str,
    body_copy: str = "",
    marketplace: str = "US",
    asin: str | None = None,
    feature_focus: str | None = None,
    contains_embedded_text_on_image: bool = False,
    contains_synthetic_human: bool = False,
    product_frame_coverage_pct: int | None = None,
) -> dict[str, Any]:
    """Run automated Amazon Ads pre-moderation compliance checks on a creative."""
    errors: list[str] = []
    warnings: list[str] = []
    checklist: list[str] = []

    max_chars = 25 if marketplace.upper() == "JP" else 50
    clean_headline = headline.strip()
    combined_copy = f"{clean_headline} {body_copy}".strip()

    # 1. Headline length
    if len(clean_headline) > max_chars:
        errors.append(
            f"Headline is {len(clean_headline)} chars (max {max_chars} chars for {marketplace.upper()})."
        )
    elif len(clean_headline) < 8:
        warnings.append("Headline is very short (<8 chars); consider front-loading a clear product benefit.")

    # 2. ALL CAPS detection
    alpha_chars = [c for c in clean_headline if c.isalpha()]
    if len(alpha_chars) >= 6 and clean_headline.isupper():
        errors.append("Headline is in ALL CAPS — Amazon moderation rejects all-uppercase headlines.")

    # 3. Emoji detection
    if EMOJI_RE.search(combined_copy):
        errors.append("Emojis/emoticons are prohibited in Amazon Sponsored Ads copy and video overlays.")

    # 4. Prohibited promotional / superlative claims
    for pattern, reason in PROHIBITED_CLAIM_PATTERNS:
        if re.search(pattern, combined_copy, flags=re.IGNORECASE):
            errors.append(reason)

    # 5. Format-specific visual & video rules
    if ad_type in {"Sponsored Brand", "Sponsored Display"}:
        if contains_embedded_text_on_image:
            errors.append(
                f"{ad_type} custom images MUST NOT contain embedded text, logos, badges, or fake CTA buttons."
            )
        checklist.extend(
            [
                "Verify custom image is >=1200x628 px (1.91:1), JPEG/PNG, <=5 MB, sRGB, with zero text/logo overlays.",
                "Verify Brand Logo is >=400x400 px (1:1), <=1 MB on white or transparent background.",
            ]
        )

    canonical_filename: str | None = None
    if ad_type == "Sponsored Products Video":
        canonical_filename = build_sp_video_filename(asin, feature_focus)
        checklist.extend(
            [
                f"Use Amazon multi-video naming convention: {canonical_filename}",
                "Confirm clip focuses on ONE distinct product feature (1-5 feature videos per ASIN).",
                "Confirm 100% silent comprehension (Amazon strips audio from Sponsored Products video).",
                "Confirm zero static slideshows, zero bare 360-degree spins, and zero letterboxing.",
            ]
        )
        if product_frame_coverage_pct is not None and product_frame_coverage_pct < 50:
            errors.append(
                f"Product occupies {product_frame_coverage_pct}% of frame — Amazon SP Video requires >=50% product frame coverage."
            )
        else:
            checklist.append("Confirm physical product occupies >=50% of the video frame.")

    if ad_type == "Sponsored Brands Video":
        checklist.extend(
            [
                "Confirm 6-45s duration (15-30s optimal), 1920x1080 (16:9 or 9:16), MP4/MOV <=500 MB.",
                "Confirm hero product appears within first 3 seconds with legible mute-first captions.",
                "Confirm zero letterboxing, no star ratings/prices baked in, and no fake play buttons.",
            ]
        )

    if contains_synthetic_human:
        warnings.append(
            "Synthetic/AI-generated human detected: attach Amazon's mandatory AI/synthetic-person disclosure tag before DataDoe upload."
        )

    score = max(0, 100 - len(errors) * 25 - len(warnings) * 8)
    passed = len(errors) == 0

    return {
        "ad_type": ad_type,
        "marketplace": marketplace.upper(),
        "passed": passed,
        "readiness_score": score,
        "headline_char_count": len(clean_headline),
        "headline_char_limit": max_chars,
        "errors": errors,
        "warnings": warnings,
        "pre_flight_checklist": checklist,
        "canonical_sp_video_filename": canonical_filename,
    }


def build_format_system_prompt(ad_type: str) -> str:
    """Return an Amazon-policy-hardened system prompt tailored to the target ad format."""
    base = (
        "You are an Amazon Sponsored Ads Creative Director engineered for first-pass Amazon moderation approval "
        "and maximum CTR/CVR/ROAS. Follow EVERY Amazon policy strictly:\n"
        "- Headline MUST be <= 50 characters, natural title/sentence case (NEVER ALL CAPS), zero emojis, "
        "zero excessive punctuation, zero prohibited claims ('Best Seller', '#1', 'Cheapest', 'Sale ends today', 'Free Shipping').\n"
        "- DECOUPLE copy from visuals: any custom image direction MUST specify ZERO embedded text, logos, badges, "
        "borders, or fake CTA buttons (Amazon renders price, Prime, stars, and CTAs natively).\n"
    )
    if ad_type == "Sponsored Display":
        base += (
            "- Format is SPONSORED DISPLAY: tailor visual direction to funnel stage (lifestyle problem-solving for upper funnel, "
            "crisp hero detail for retargeting) on a clean 1200x628 (1.91:1) canvas with zero overlaid UI.\n"
        )
    elif ad_type == "Sponsored Brands Video":
        base += (
            "- Format is SPONSORED BRANDS VIDEO (15-30s sweet spot, 16:9 or 9:16, muted autoplay): "
            "write body_copy as a concise 0-3s hook + mute-first visual & caption beat.\n"
        )
    elif ad_type == "Sponsored Products Video":
        base += (
            "- Format is SPONSORED PRODUCTS VIDEO (Multi-Video / One Feature per Video update): "
            "each variant MUST isolate ONE distinct product feature in real-world action (never a slideshow or 360 spin), "
            "designed 100% silently (audio is stripped on upload) with the physical product filling >=50% of the frame.\n"
        )
    else:
        base += (
            "- Format is SPONSORED BRANDS (Product Collection / Store Spotlight): "
            "front-load the primary differentiator in the <=50-char headline and pair with a clean 1200x628 single-hero lifestyle scene.\n"
        )

    base += (
        "Return strict JSON with key 'variants': list of objects with keys "
        "'headline' (<=50 chars), 'body_copy' (<=130 chars), 'cta_text' (<=24 chars)."
    )
    return base
