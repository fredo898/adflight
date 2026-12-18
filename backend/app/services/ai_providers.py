"""Pluggable AI Studio & AI Strategist provider layer (Mock, Gemini, OpenAI).

All providers share a uniform async interface so GitHub visitors can explore the
entire creative generation & split-test strategist flow with zero API keys, while
teams can flip `AI_DEFAULT_PROVIDER=gemini` or `openai` in `.env` for live calls.
"""

from __future__ import annotations

import json
import re
from typing import Any

import httpx

from app.config import get_settings
from app.models import BrandAsset, ScrapedAd, SplitTest
from app.services.amazon_compliance import build_format_system_prompt, build_sp_video_filename

DEMO_CREATIVE_IMAGES = [
    "/demo/everleaf-backpack.jpg",
    "/demo/everleaf-hiker.jpg",
    "/demo/hiking-boot.jpg",
    "/demo/green-bottle.jpg",
    "/demo/nexora-desk.jpg",
    "/demo/alpine-peaks.jpg",
]


def _pick_image_for_variant(
    idx: int,
    assets: list[BrandAsset],
    reference_ads: list[ScrapedAd],
) -> str:
    if assets:
        return assets[idx % len(assets)].file_url
    if reference_ads:
        return reference_ads[idx % len(reference_ads)].image_url
    return DEMO_CREATIVE_IMAGES[idx % len(DEMO_CREATIVE_IMAGES)]


def _parse_json_block(text: str) -> dict[str, Any] | None:
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence:
        cleaned = fence.group(1)
    try:
        return json.loads(cleaned)
    except Exception:
        return None


def _build_mock_variants(
    prompt: str,
    brand_name: str,
    ad_type: str,
    num_variants: int,
    assets: list[BrandAsset],
    reference_ads: list[ScrapedAd],
) -> list[dict[str, str]]:
    """Deterministic, Amazon-compliant creative variants tailored to the prompt."""
    prompt_lower = prompt.lower()
    is_desk = any(w in prompt_lower for w in ("desk", "office", "workspace", "ergonomic"))
    is_bottle = any(w in prompt_lower for w in ("bottle", "hydration", "fuel", "drink", "energy"))

    if ad_type == "Sponsored Products Video":
        angles = [
            (
                "Feature 1: Waterproof Shell Pour Test",
                "Silent 10s clip (product >=60% frame): water beads off recycled shell in heavy rain. File: "
                + build_sp_video_filename("B0EVR1PACK", "Waterproof-Shell-Test"),
                "Watch Feature",
            ),
            (
                "Feature 2: One-Hand Quick-Load Access",
                "Silent 8s close-up (product >=55% frame): wide-mouth zipper packs laptop & gear smoothly. File: "
                + build_sp_video_filename("B0EVR1PACK", "Quick-Load-Access"),
                "Watch Feature",
            ),
            (
                "Feature 3: Breathable Ergonomic Harness",
                "Silent 12s trail demo (product >=50% frame): hiker adjusts chest strap & padded lumbar vent. File: "
                + build_sp_video_filename("B0EVR1PACK", "Ergonomic-Harness"),
                "Watch Feature",
            ),
            (
                "Feature 4: Ultralight Cabin-Ready Fit",
                "Silent 9s travel demo (product >=55% frame): 28L pack slides cleanly under airplane seat. File: "
                + build_sp_video_filename("B0EVR1PACK", "Cabin-Ready-Fit"),
                "Watch Feature",
            ),
        ]
    elif ad_type == "Sponsored Brands Video":
        angles = [
            (
                "Built for the Wild. Made for You.",
                "0-3s muted hook: hiker crosses alpine ridge in golden light; bold captions highlight 100% recycled weatherproof build (15s 16:9).",
                "Shop Brand Store",
            ),
            (
                "Carry Light. Go Far.",
                "0-3s muted hook: rain-beading macro shot into trail lifestyle cutdown; zero letterboxing, crisp captions (20s 9:16/16:9).",
                "Explore Lineup",
            ),
        ]
    elif is_desk:
        angles = [
            ("Work Focused. Anywhere.", "Ergonomic walnut workspaces built for deep focus and clutter-free performance.", "Explore Desk Line"),
            ("Designed for Flow State.", "Quiet standing desks engineered for posture, clarity, and all-day comfort.", "Shop Workspace"),
            ("Elevate Your Daily Studio.", "Minimalist office essentials crafted with sustainable timber and matte steel.", "View Collection"),
            ("Built for Modern Teams.", "Seamless cable routing and ergonomic support — backed by a 10-year guarantee.", "Shop Now"),
        ]
    elif is_bottle:
        angles = [
            ("Fuel Every Mile Naturally.", "Clean hydration & sustained energy crafted without synthetic additives.", "Shop Hydration"),
            ("Zero Crash. Pure Momentum.", "Insulated performance gear engineered for trail, gym, and daily commutes.", "Explore Lineup"),
            ("Cold for 24h. Built to Last.", "Recycled stainless steel vessels designed to replace single-use plastic.", "Shop Now"),
            ("Nature-Powered Performance.", "Trusted by endurance athletes who demand clean ingredients and rugged design.", "Visit Store"),
        ]
    else:
        angles = [
            ("Carry Light. Go Far.", "Thoughtful eco-friendly design engineered for every trail and weekend expedition.", "Shop Trail Packs"),
            ("Built for the Wild. Made for You.", "Durable, sustainable recycled canvas with ergonomic support for rugged terrain.", "Explore Outdoor"),
            ("Leave Only Footprints.", "Weatherproof adventure packs crafted from 100% ocean-bound recycled nylon.", "Shop Everleaf"),
            ("Trail-Proven Sustainability.", "Lifetime-backed packs built for misty ridges, long climbs, and daily commutes.", "Visit Brand Store"),
        ]

    variants: list[dict[str, str]] = []
    for idx in range(num_variants):
        headline, body, cta = angles[idx % len(angles)]
        label = f"Variant {chr(65 + idx)}"
        variants.append(
            {
                "variant_label": label,
                "headline": headline,
                "body_copy": body,
                "cta_text": cta,
                "image_url": _pick_image_for_variant(idx, assets, reference_ads),
                "model_name": "adflight-mock-studio-v1",
            }
        )
    return variants


async def generate_ad_creatives(
    prompt: str,
    brand_name: str,
    ad_type: str,
    num_variants: int,
    assets: list[BrandAsset],
    reference_ads: list[ScrapedAd],
    provider_override: str | None = None,
) -> tuple[str, list[dict[str, str]]]:
    """Generate Amazon Sponsored Ad creative variants via Mock, Gemini, or OpenAI."""
    settings = get_settings()
    provider = provider_override or settings.ai_default_provider

    ref_summary = "; ".join(f"{ad.brand_name}: '{ad.headline}'" for ad in reference_ads[:3]) or "None"
    asset_summary = ", ".join(f"{a.title} ({a.asset_type})" for a in assets[:4]) or "Brand default hero imagery"

    system_prompt = build_format_system_prompt(ad_type)
    user_prompt = (
        f"Brand: {brand_name}\nAd Format: {ad_type}\nNum Variants: {num_variants}\n"
        f"Reference Competitor Ads: {ref_summary}\nUploaded Brand Assets: {asset_summary}\n"
        f"Creative Brief: {prompt}"
    )

    if provider == "gemini" and settings.gemini_api_key:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.gemini_text_model}:generateContent?key={settings.gemini_api_key}"
        )
        payload = {
            "contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
            raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
            parsed = _parse_json_block(raw_text)
            if parsed and isinstance(parsed.get("variants"), list) and parsed["variants"]:
                out = []
                for idx, v in enumerate(parsed["variants"][:num_variants]):
                    out.append(
                        {
                            "variant_label": f"Variant {chr(65 + idx)}",
                            "headline": str(v.get("headline", "Built to Perform."))[:120],
                            "body_copy": str(v.get("body_copy", prompt[:110]))[:220],
                            "cta_text": str(v.get("cta_text", "Shop Now"))[:40],
                            "image_url": _pick_image_for_variant(idx, assets, reference_ads),
                            "model_name": settings.gemini_text_model,
                        }
                    )
                return "gemini", out
        except Exception:
            # Graceful fallback to mock with transparent provider label
            pass

    if provider == "openai" and settings.openai_api_key:
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {settings.openai_api_key}"}
        payload = {
            "model": settings.openai_text_model,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
            raw_text = data["choices"][0]["message"]["content"]
            parsed = _parse_json_block(raw_text)
            if parsed and isinstance(parsed.get("variants"), list) and parsed["variants"]:
                out = []
                for idx, v in enumerate(parsed["variants"][:num_variants]):
                    out.append(
                        {
                            "variant_label": f"Variant {chr(65 + idx)}",
                            "headline": str(v.get("headline", "Built to Perform."))[:120],
                            "body_copy": str(v.get("body_copy", prompt[:110]))[:220],
                            "cta_text": str(v.get("cta_text", "Shop Now"))[:40],
                            "image_url": _pick_image_for_variant(idx, assets, reference_ads),
                            "model_name": settings.openai_text_model,
                        }
                    )
                return "openai", out
        except Exception:
            pass

    return "mock", _build_mock_variants(prompt, brand_name, ad_type, num_variants, assets, reference_ads)


async def run_ai_strategist(
    split_test: SplitTest,
    variant_a_headline: str,
    variant_b_headline: str,
    question: str,
    provider_override: str | None = None,
) -> dict[str, Any]:
    """Analyze split-test metrics (CTR, CVR, ROAS) and answer creative strategy questions."""
    settings = get_settings()
    provider = provider_override or settings.ai_default_provider

    ctr_lift = round(((split_test.b_ctr - split_test.a_ctr) / max(split_test.a_ctr, 0.01)) * 100, 1)
    cvr_lift = round(((split_test.b_cvr - split_test.a_cvr) / max(split_test.a_cvr, 0.01)) * 100, 1)
    roas_lift = round(((split_test.b_roas - split_test.a_roas) / max(split_test.a_roas, 0.01)) * 100, 1)

    context = (
        f"Split Test: {split_test.name} (Campaign: {split_test.campaign_name})\n"
        f"Variant A ('{variant_a_headline}'): CTR {split_test.a_ctr}%, CVR {split_test.a_cvr}%, ROAS {split_test.a_roas}x\n"
        f"Variant B ('{variant_b_headline}'): CTR {split_test.b_ctr}%, CVR {split_test.b_cvr}%, ROAS {split_test.b_roas}x\n"
        f"Winner: {split_test.winner} at {split_test.confidence_level}% confidence.\n"
        f"User question: {question}"
    )

    if provider == "gemini" and settings.gemini_api_key:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.gemini_text_model}:generateContent?key={settings.gemini_api_key}"
        )
        prompt = (
            "You are an Amazon Sponsored Ads Performance Strategist. Return JSON with keys "
            "'answer' (string, 2-4 crisp sentences), 'creative_drivers' (list of 3 short strings), "
            "and 'recommended_next_tests' (list of 3 actionable test ideas).\n\n" + context
        )
        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                resp = await client.post(
                    url,
                    json={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"responseMimeType": "application/json"},
                    },
                )
                resp.raise_for_status()
                parsed = _parse_json_block(resp.json()["candidates"][0]["content"]["parts"][0]["text"])
                if parsed and parsed.get("answer"):
                    return {
                        "provider_used": "gemini",
                        "answer": parsed["answer"],
                        "creative_drivers": parsed.get("creative_drivers", [])[:3],
                        "recommended_next_tests": parsed.get("recommended_next_tests", [])[:3],
                    }
        except Exception:
            pass

    if provider == "openai" and settings.openai_api_key:
        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                    json={
                        "model": settings.openai_text_model,
                        "response_format": {"type": "json_object"},
                        "messages": [
                            {
                                "role": "system",
                                "content": (
                                    "You are an Amazon Sponsored Ads Performance Strategist. Return JSON with keys "
                                    "'answer' (2-4 crisp sentences), 'creative_drivers' (3 short strings), "
                                    "and 'recommended_next_tests' (3 short strings)."
                                ),
                            },
                            {"role": "user", "content": context},
                        ],
                    },
                )
                resp.raise_for_status()
                parsed = _parse_json_block(resp.json()["choices"][0]["message"]["content"])
                if parsed and parsed.get("answer"):
                    return {
                        "provider_used": "openai",
                        "answer": parsed["answer"],
                        "creative_drivers": parsed.get("creative_drivers", [])[:3],
                        "recommended_next_tests": parsed.get("recommended_next_tests", [])[:3],
                    }
        except Exception:
            pass

    winner_label = "Variant B" if split_test.winner == "variant_b" else "Variant A"
    answer = (
        f"{winner_label} ('{variant_b_headline}') is leading across all funnel metrics with "
        f"+{ctr_lift}% higher CTR ({split_test.b_ctr}% vs {split_test.a_ctr}%), "
        f"+{cvr_lift}% CVR lift ({split_test.b_cvr}% vs {split_test.a_cvr}%), and "
        f"+{roas_lift}% stronger ROAS ({split_test.b_roas}x vs {split_test.a_roas}x) at "
        f"{split_test.confidence_level}% statistical confidence. "
        f"In-context human lifestyle framing combined with benefit-forward copy ('Made for You') "
        f"signals real-world scale and trust faster than isolated studio shots on mobile search results."
    )
    return {
        "provider_used": "mock",
        "answer": (
            f"Looking at your Sponsored Ads keyword performance: {winner_label} ('{variant_b_headline}') leads "
            f"with +{ctr_lift}% higher CTR ({split_test.b_ctr}% vs {split_test.a_ctr}%), +{cvr_lift}% CVR lift, "
            f"and {split_test.b_roas}x ROAS. Across your Water Bottle campaigns, Travel keywords are converting at "
            f"0.85% CTR (6.8x ROAS), while School keywords showing the same Travel creative drop to 0.40% CTR (3.3x ROAS) — "
            f"swapping in a School-specific creative for those school-keyword campaigns is your highest-leverage win."
        ),
        "creative_drivers": [
            "Travel water bottle creative matches Travel search intent (0.87% CTR) but misses School intent (0.40% CTR)",
            "Human-in-scene lifestyle visual adds immediate scale & emotional context on mobile SERPs (+38% CTR)",
            "Benefit-forward headline ('Made for You') lifts post-click conversion rate to 15.7% CVR",
        ],
        "recommended_next_tests": [
            "Push a dedicated School-focused water bottle creative to 'SB | Water Bottle | School & Campus' campaign",
            "Split-test a commuter-focused creative for 'sustainable laptop commuter backpack' (currently 0.33% CTR)",
            "Launch 3 silent 1-feature-per-video Sponsored Products clips (Waterproof, Quick-Load, Harness)",
        ],
    }
