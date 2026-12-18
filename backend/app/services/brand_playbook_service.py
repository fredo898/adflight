"""Brand & Product Reverse-Engineering Playbook Service.

Implements the end-to-end high-level workflow inspired by JuneYaooo/rea-video:
  1. Upload Brand + Product (plus optional ASIN / custom keywords / brand assets)
  2. Expand buyer-intent keyword clusters around the product category
  3. Pull & scan winning Amazon Sponsored Ads + Sponsored Brands Videos across keywords
  4. Apply rea-video shot-by-shot forensics (Live Action vs AI vs 3D vs Code,
     camera, lighting, transitions, observed vs made~ inferred) across the winners
  5. Synthesize a Brand-specific Master Remake Playbook, layered VIDEO.md spec,
     3-slot SP Multi-Video plan, and 1-click AI Studio generation briefs.
"""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.models import BrandAsset, ScrapedAd
from app.services.ad_analysis_service import analyze_scraped_ad
from app.services.apify_service import run_apify_scrape
from app.services.amazon_compliance import build_sp_video_filename
from app.services.videomd_exporter import (
    PRODUCTION_LABELS,
    estimate_tokens,
)


def _clean_product_core(product_name: str, brand_name: str) -> str:
    """Strip brand words / punctuation to get clean category search core (e.g. 'Gracie West Dish Cloth' -> 'dish cloth')."""
    text = re.sub(r"[^A-Za-z0-9\s-]", " ", product_name or "").strip()
    brand_words = {w.lower() for w in re.findall(r"[A-Za-z0-9]+", brand_name or "") if len(w) > 2}
    words = [w for w in text.split() if w.lower() not in brand_words]
    core = " ".join(words).strip() or text or "product"
    # Detect well-known noun tails for sharper category search
    lower = core.lower()
    for tail in (
        "dish cloth",
        "dish cloths",
        "swedish dishcloth",
        "running shoes",
        "hiking boots",
        "water bottle",
        "cast cover",
        "standing desk",
        "hiking backpack",
        "trail mix",
        "healthy snacks",
        "protein bar",
        "coffee maker",
    ):
        if tail in lower:
            return tail
    # Keep last 2-3 words if long product title
    parts = core.split()
    if len(parts) > 3:
        return " ".join(parts[-2:]).lower()
    return core.lower()


def expand_product_keywords(
    brand_name: str,
    product_name: str,
    extra_keywords: list[str] | None = None,
) -> list[dict[str, str]]:
    """Expand a Brand + Product into 5 Amazon buyer-intent keyword clusters."""
    core = _clean_product_core(product_name, brand_name)
    lower = f"{brand_name} {product_name}".lower()

    clusters: list[dict[str, str]] = []

    if any(k in lower for k in ("dish cloth", "dishcloth", "kitchen towel", "cleaning cloth")):
        clusters = [
            {"cluster": "Core Category", "keyword": "dish cloth", "intent": "High-volume generic category head term"},
            {"cluster": "Eco / Reusable", "keyword": "swedish dish cloth", "intent": "Eco-conscious absorbent cloth shoppers"},
            {"cluster": "Material & Bulk", "keyword": "cotton kitchen dish cloths", "intent": "Everyday multi-pack replacement buyers"},
            {"cluster": "Performance", "keyword": "quick dry absorbent dish rags", "intent": "Problem-aware odor/absorbency buyers"},
            {"cluster": "Brand / Product", "keyword": f"{brand_name} {core}".strip(), "intent": "Brand defense & direct product search"},
        ]
    elif any(k in lower for k in ("snack", "nut", "dried fruit", "trail mix", "healthy earth")):
        clusters = [
            {"cluster": "Core Category", "keyword": "healthy snacks variety pack", "intent": "High-volume snack box & variety shoppers"},
            {"cluster": "Nut & Fruit", "keyword": "dried fruit and nut mix", "intent": "Ingredient-specific healthy snackers"},
            {"cluster": "Office & Travel", "keyword": "healthy office snacks individually wrapped", "intent": "Grab-and-go commuter & workplace buyers"},
            {"cluster": "Dietary Benefit", "keyword": "heart healthy trail mix snacks", "intent": "Health-conscious clean-ingredient shoppers"},
            {"cluster": "Brand / Product", "keyword": f"{brand_name}".strip(), "intent": "Brand defense & repeat buyers"},
        ]
    elif any(k in lower for k in ("shoe", "sneaker", "runner", "footwear", "nike")):
        clusters = [
            {"cluster": "Core Category", "keyword": core if "shoe" in core else "running shoes", "intent": "Head category search traffic"},
            {"cluster": "Comfort & Cushion", "keyword": "cushioned lightweight running shoes", "intent": "Pain-relief & marathon comfort buyers"},
            {"cluster": "Daily Trainer", "keyword": "men women walking and running shoes", "intent": "Everyday versatile athletic shoppers"},
            {"cluster": "Performance", "keyword": "breathable mesh athletic sneakers", "intent": "Feature-driven breathable fit buyers"},
            {"cluster": "Brand / Product", "keyword": f"{brand_name} {core}".strip(), "intent": "Branded high-intent search"},
        ]
    elif any(k in lower for k in ("cast", "shower", "bandage", "wound")):
        clusters = [
            {"cluster": "Core Category", "keyword": "cast cover for shower", "intent": "Urgent post-injury / surgery buyers"},
            {"cluster": "Body Part Specific", "keyword": "waterproof leg cast cover shower", "intent": "High-converting limb-specific queries"},
            {"cluster": "Ease of Use", "keyword": "reusable arm cast protector bag", "intent": "Solo self-application shoppers"},
            {"cluster": "Wound / Bandage", "keyword": "waterproof bandage cover for shower", "intent": "Adjacent wound-care audience"},
            {"cluster": "Brand / Product", "keyword": f"{brand_name} {core}".strip(), "intent": "Brand search defense"},
        ]
    elif any(k in lower for k in ("bottle", "tumbler", "hydration")):
        clusters = [
            {"cluster": "Core Category", "keyword": "insulated water bottle", "intent": "Head category search traffic"},
            {"cluster": "Travel & Commute", "keyword": "leakproof travel water bottle", "intent": "Carry-on & cup-holder buyers"},
            {"cluster": "School & Kids", "keyword": "school backpack water bottle", "intent": "Spill-proof campus & parent buyers"},
            {"cluster": "Gym & Outdoor", "keyword": "stainless steel sports water bottle", "intent": "24h ice retention fitness buyers"},
            {"cluster": "Brand / Product", "keyword": f"{brand_name} {core}".strip(), "intent": "Branded search defense"},
        ]
    else:
        clusters = [
            {"cluster": "Core Category", "keyword": core, "intent": "Primary head category keyword"},
            {"cluster": "Top Rated / Best", "keyword": f"best {core}", "intent": "Comparison-stage shoppers"},
            {"cluster": "Feature & Benefit", "keyword": f"premium {core}", "intent": "Quality-focused high-AOV buyers"},
            {"cluster": "Everyday Use", "keyword": f"{core} set", "intent": "Value & bundle shoppers"},
            {"cluster": "Brand / Product", "keyword": f"{brand_name} {core}".strip(), "intent": "Brand defense & direct demand"},
        ]

    # Merge any user-supplied extra keywords at the front
    seen = {c["keyword"].lower() for c in clusters}
    for kw in (extra_keywords or []):
        clean = kw.strip()
        if clean and clean.lower() not in seen:
            clusters.insert(0, {"cluster": "Custom Target", "keyword": clean, "intent": "User-specified priority keyword"})
            seen.add(clean.lower())

    return clusters[:6]


def _score_winner_ad(ad: ScrapedAd) -> tuple[int, int, int]:
    """Sort winning ads: playable live MP4 SB Videos first, then SB Banners, then by reviews & quality."""
    has_mp4 = 1 if ad.video_url else 0
    is_sb = 2 if "brands video" in (ad.ad_type or "").lower() else (1 if "brand" in (ad.ad_type or "").lower() else 0)
    return (has_mp4, is_sb, (ad.quality_score or 0) + min(20, (ad.review_count or 0) // 200))


async def run_brand_reverse_engineering_playbook(
    db: Session,
    brand_name: str,
    product_name: str,
    asin: str | None = None,
    extra_keywords: list[str] | None = None,
    marketplace: str = "US",
    run_live_scrape: bool = False,
    max_keywords_to_scrape: int = 1,
) -> dict[str, Any]:
    """Execute full Brand + Product -> Keywords -> Winning Ads -> rea-video Forensics Playbook."""
    clusters = expand_product_keywords(brand_name, product_name, extra_keywords)
    primary_keywords = [c["keyword"] for c in clusters]

    scrape_summary: list[dict[str, Any]] = []
    if run_live_scrape:
        for kw in primary_keywords[: max(1, min(2, max_keywords_to_scrape))]:
            run_id, mode, received, inserted, skipped = await run_apify_scrape(
                db=db,
                search_keyword=kw,
                marketplace=marketplace,
                max_items=8,
                use_live_apify=True,
            )
            scrape_summary.append(
                {
                    "keyword": kw,
                    "mode": mode,
                    "received": received,
                    "inserted": len(inserted),
                    "skipped": skipped,
                    "run_id": run_id,
                }
            )

    # Gather matching ads across the expanded keywords
    all_ads = db.query(ScrapedAd).order_by(desc(ScrapedAd.created_at)).all()
    kw_tokens = {
        tok
        for kw in primary_keywords
        for tok in re.findall(r"[a-z0-9]+", kw.lower())
        if len(tok) > 2 and tok not in {"for", "and", "the", "best", "set", "with", "pack"}
    }

    matched_ads: list[ScrapedAd] = []
    for ad in all_ads:
        ad_kw = (ad.search_keyword or "").lower()
        ad_hay = f"{ad_kw} {ad.brand_name or ''} {ad.headline or ''}".lower()
        if any(pk.lower() in ad_kw or ad_kw in pk.lower() for pk in primary_keywords):
            matched_ads.append(ad)
        elif sum(1 for tok in kw_tokens if tok in ad_hay) >= 2:
            matched_ads.append(ad)

    # Fallback: if zero exact category matches yet, benchmark against the top playable SB Videos in the database
    used_cross_category_fallback = False
    if not matched_ads:
        used_cross_category_fallback = True
        matched_ads = [a for a in all_ads if a.video_url or "brand" in (a.ad_type or "").lower()][:6]

    matched_ads.sort(key=_score_winner_ad, reverse=True)
    winning_ads = matched_ads[:6]

    # Run rea-video forensic teardown across top winning ads
    analyzed_winners: list[dict[str, Any]] = []
    agg_production_counts: dict[str, int] = {}
    observed_hooks: list[str] = []
    camera_setups: list[str] = []
    lighting_setups: list[str] = []

    for ad in winning_ads[:4]:
        analysis = analyze_scraped_ad(ad, db=db)
        vb = analysis["video_breakdown"]
        for method, cnt in (vb.get("production_breakdown") or {}).items():
            agg_production_counts[method] = agg_production_counts.get(method, 0) + cnt
        beats = vb.get("timeline_beats") or []
        if beats:
            observed_hooks.append(f"{ad.brand_name}: {beats[0]['visual_action']}")
            if beats[0].get("camera_spec"):
                camera_setups.append(beats[0]["camera_spec"])
            if beats[0].get("lighting_setup"):
                lighting_setups.append(beats[0]["lighting_setup"])
        analyzed_winners.append(
            {
                "ad_id": ad.id,
                "asin": ad.asin,
                "brand_name": ad.brand_name,
                "ad_type": ad.ad_type,
                "search_keyword": ad.search_keyword,
                "headline": ad.headline,
                "image_url": ad.image_url,
                "video_url": ad.video_url,
                "landing_url": ad.landing_url,
                "rating": ad.rating,
                "review_count": ad.review_count,
                "price_display": ad.price_display,
                "production_mix_verdict": vb.get("production_mix_verdict", "100% Live Action (Filmed)"),
                "hook_score": vb.get("hook_score", 90),
                "top_hook": beats[0]["visual_action"] if beats else ad.headline,
                "top_improvement": (
                    analysis["improvement_opportunities"][0]["action"]
                    if analysis.get("improvement_opportunities")
                    else "Lead with 0-3s visual proof hook."
                ),
            }
        )

    total_shots = max(1, sum(agg_production_counts.values()))
    winning_production_mix = " · ".join(
        f"{round((cnt / total_shots) * 100)}% {PRODUCTION_LABELS.get(m, m)}"
        for m, cnt in sorted(agg_production_counts.items(), key=lambda kv: kv[1], reverse=True)
    ) or "67% Live Action (Filmed) · 33% Code / Motion Graphics"

    # Match user's Asset Library files for this brand/product
    all_assets = db.query(BrandAsset).order_by(desc(BrandAsset.created_at)).limit(8).all()
    brand_assets = [
        {
            "asset_id": a.id,
            "title": a.title,
            "asset_type": a.asset_type,
            "file_url": a.file_url,
        }
        for a in all_assets[:4]
    ]

    # Build Master Reverse-Engineered Shot-by-Shot Remake Playbook for THIS Brand + Product
    core_kw = primary_keywords[0]
    asin_val = (asin or "").strip() or "B0YOURASIN"
    master_shots = [
        {
            "shot_number": 1,
            "timestamp": "0:00 – 0:03",
            "phase": "0–3s Visual Proof Scroll-Stop",
            "production_method": "live_action",
            "camera_spec": camera_setups[0] if camera_setups else "Tight Macro Close-Up · Tripod 60fps",
            "lighting_setup": lighting_setups[0] if lighting_setups else "Frontal Soft Light (5600K softbox)",
            "remake_method": "film_live",
            "remake_blueprint": (
                f"Film {brand_name} {product_name} in immediate physical proof within frame 1 (zero logo intro) "
                f"directly answering '{core_kw}' buyer skepticism. Keep physical product >=65% of frame, muted-first."
            ),
        },
        {
            "shot_number": 2,
            "timestamp": "0:03 – 0:09",
            "phase": "Hero Differentiation & Tactile Close-Up",
            "production_method": "ai_generated",
            "camera_spec": "Extreme Macro Slow Push-In · Controlled Studio Motion",
            "lighting_setup": "Key + Fill with crisp edge rim highlight",
            "remake_method": "ai_video_gen",
            "remake_blueprint": (
                f"AI Video Prompt (Veo/Kling, 16:9, 6s, silent): High-contrast macro push-in on {brand_name} {product_name} "
                f"highlighting premium texture, material craftsmanship, and hands-on ease of use for '{core_kw}' shoppers. "
                "Product occupies >=60% of frame, soft natural key+fill lighting, zero embedded text, zero letterboxing."
            ),
        },
        {
            "shot_number": 3,
            "timestamp": "0:09 – 0:15",
            "phase": "Outcome Payoff & Safe-Zone Caption Loop",
            "production_method": "code_template",
            "camera_spec": "Medium Lifestyle Reveal · Clean Hero Silhouette",
            "lighting_setup": "Clean Natural Daylight",
            "remake_method": "code_overlay",
            "remake_blueprint": (
                f"Remotion / Caption Spec: Overlay a crisp 3–5 word {brand_name} benefit hook in the upper third safe zone "
                "(y: 8–20%, strictly avoiding Amazon's bottom 20% mute/scrubber controls). Zero fake star ratings or prices; seamless loop to Shot 1."
            ),
        },
    ]

    # 3-Slot Sponsored Products Multi-Video Blueprint tailored to this Brand + Product
    sp_video_plan = [
        {
            "slot_number": 1,
            "feature_focus": f"{product_name} Primary Proof Test",
            "canonical_filename": build_sp_video_filename(asin_val, f"{core_kw}-Proof-Test"),
            "duration_seconds": 10,
            "audio_mode": "Audio Stripped (Silent-First)",
            "product_frame_pct": 66,
            "hook_0_3s": f"0–3s physical demonstration proving why {brand_name} {product_name} outperforms generic '{core_kw}' listings.",
            "compliance_checks": ["1 Feature / Video", "66% Product Frame (>=50%)", "No Slideshow / 360° Spin", "Zero Letterboxing"],
        },
        {
            "slot_number": 2,
            "feature_focus": "Hands-On Ease of Use & Fit",
            "canonical_filename": build_sp_video_filename(asin_val, f"{core_kw}-Ease-Of-Use"),
            "duration_seconds": 9,
            "audio_mode": "Audio Stripped (Silent-First)",
            "product_frame_pct": 62,
            "hook_0_3s": f"Real hands demonstrating effortless everyday setup and tactile quality of {brand_name} {product_name}.",
            "compliance_checks": ["1 Feature / Video", "62% Product Frame (>=50%)", "No Slideshow / 360° Spin", "Zero Letterboxing"],
        },
        {
            "slot_number": 3,
            "feature_focus": "Material Quality & Value Pack Reveal",
            "canonical_filename": build_sp_video_filename(asin_val, f"{core_kw}-Quality-Detail"),
            "duration_seconds": 11,
            "audio_mode": "Audio Stripped (Silent-First)",
            "product_frame_pct": 60,
            "hook_0_3s": f"Close-up quality/durability check showcasing materials and full package contents for {brand_name} {product_name}.",
            "compliance_checks": ["1 Feature / Video", "60% Product Frame (>=50%)", "No Slideshow / 360° Spin", "Zero Letterboxing"],
        },
    ]

    # Compile Master Layered VIDEO.md Playbook for this Brand + Product
    winner_md_lines = [
        f"- **{w['brand_name']}** (`{w['ad_type']}`, keyword `{w['search_keyword']}`): {w['headline']} — *Made~: {w['production_mix_verdict']}* | Fix: {w['top_improvement']}"
        for w in analyzed_winners
    ]
    timeline_md = [
        f"S0{s['shot_number']} [{s['timestamp']}] phase=\"{s['phase']}\" | camera=\"{s['camera_spec']}\" | lighting=\"{s['lighting_setup']}\" | made~={s['production_method']} | remake={s['remake_method']}"
        for s in master_shots
    ]
    master_md_body = "\n".join(
        [
            f"# VIDEO.md Master Playbook — {brand_name} · {product_name}",
            "",
            "## L1 · Category Keyword Clusters & Winning Production Verdict",
            f"- **Brand & Product:** {brand_name} — {product_name} (`ASIN: {asin_val}`, Marketplace: `{marketplace}`)",
            f"- **Target Keywords:** {', '.join(f'`{k}`' for k in primary_keywords)}",
            f"- **Category Winning Production Mix (`made~`):** {winning_production_mix}",
            f"- **Winners Analyzed:** {len(analyzed_winners)} ads/videos across {len(all_ads)} indexed ads",
            "",
            "### What's Working Across Competitors",
            *winner_md_lines,
            "",
            "## L2 · Master Remake Timeline (`videomd-timeline`)",
            "```videomd-timeline",
            *timeline_md,
            "```",
            "",
            "## L3 · Shot-by-Shot Remake Blueprints (Shooting Plan + AI Prompts + Code Spec)",
            *[
                f"### Shot 0{s['shot_number']} ({s['timestamp']}) — {s['phase']}\n"
                f"- **Origin (`made~`):** `{s['production_method']}` | **Camera:** {s['camera_spec']} | **Lighting:** {s['lighting_setup']}\n"
                f"- **Remake Plan (`{s['remake_method']}`):** {s['remake_blueprint']}"
                for s in master_shots
            ],
            "",
            "## L4 · 3-Slot Sponsored Products Multi-Video Plan",
            *[
                f"- **Slot #{sl['slot_number']} (`{sl['canonical_filename']}`):** {sl['feature_focus']} ({sl['duration_seconds']}s, silent, {sl['product_frame_pct']}% frame) — {sl['hook_0_3s']}"
                for sl in sp_video_plan
            ],
        ]
    )
    tok_est = estimate_tokens(master_md_body) + 85
    master_video_md = "\n".join(
        [
            "---",
            "format: videomd",
            "version: 1",
            "producer: adflight-brand-playbook (inspired by JuneYaooo/rea-video)",
            f"brand: \"{brand_name}\"",
            f"product: \"{product_name}\"",
            f"asin: \"{asin_val}\"",
            f"marketplace: \"{marketplace}\"",
            f"keywords: [{', '.join(primary_keywords)}]",
            f"winning_production_mix~: \"{winning_production_mix}\"",
            f"tokens: {tok_est}",
            "---",
            "",
            master_md_body,
        ]
    )

    sb_banner_brief = (
        f"Create a high-converting Sponsored Brand custom lifestyle creative (1200x628, ZERO embedded text or logos on image) "
        f"for {brand_name} — {product_name} targeting '{core_kw}' shoppers. Outperform category winners "
        f"({', '.join(w['brand_name'] for w in analyzed_winners[:3])}) with crisp >=60% product focus and a <=50-char headline."
    )
    sb_video_brief = (
        f"Produce a 15-second Sponsored Brands Video (16:9, muted autoplay, upper-safe captions) for {brand_name} — {product_name} "
        f"on '{core_kw}'. Follow our reverse-engineered 3-shot playbook ({winning_production_mix}): "
        f"Shot 1 (0-3s): {master_shots[0]['remake_blueprint']} "
        f"Shot 2 (3-9s): {master_shots[1]['remake_blueprint']}"
    )
    sp_video_brief = (
        f"Produce 3 silent Sponsored Products Feature Videos (9-11s, audio stripped, >=60% product frame, zero letterboxing) "
        f"for {brand_name} — {product_name} ({asin_val}): "
        f"1) {sp_video_plan[0]['canonical_filename']}, 2) {sp_video_plan[1]['canonical_filename']}, 3) {sp_video_plan[2]['canonical_filename']}."
    )

    # Clear, user-facing Creative Improvement Hypothesis ("Here's how we'll beat them -> Push to Produce -> Approve -> Upload")
    top_winner_names = ", ".join(w["brand_name"] for w in analyzed_winners[:3]) or "category leaders"
    improvement_hypothesis = {
        "headline": f"How We'll Improve Video Ads for {brand_name} — {product_name} on '{core_kw}'",
        "why_competitors_win": (
            f"Top running ads ({top_winner_names}) dominate '{core_kw}' using {winning_production_mix} "
            f"and immediate visual demonstration in the first 3 seconds."
        ),
        "where_we_beat_them": (
            f"Most competitors cram multiple claims into one generic clip and place captions in Amazon's mobile mute-bar zone. "
            f"Our hypothesis: pair a 0–2s macro proof shot of {brand_name} {product_name} (>=65% product frame) with upper-third "
            f"silent-first captions and 3 single-feature SP Multi-Video cuts to lift scroll-stop hold rate and keyword-to-creative relevance."
        ),
        "approval_to_amazon_steps": [
            "1. Push the button below to produce reverse-engineered video & banner variants",
            "2. Review & click Approved (in-app or via shareable brand review link)",
            "3. Push 1-click into Amazon Sponsored Brands v4 / Sponsored Products Video",
        ],
    }

    return {
        "brand_name": brand_name,
        "product_name": product_name,
        "asin": asin,
        "marketplace": marketplace,
        "keyword_clusters": clusters,
        "scrape_summary": scrape_summary,
        "used_cross_category_fallback": used_cross_category_fallback,
        "total_matched_ads": len(matched_ads),
        "winning_production_mix": winning_production_mix,
        "production_breakdown": agg_production_counts,
        "improvement_hypothesis": improvement_hypothesis,
        "winning_ads": analyzed_winners,
        "master_shots": master_shots,
        "sp_video_plan": sp_video_plan,
        "brand_assets": brand_assets,
        "master_video_md": master_video_md,
        "videomd_token_estimate": estimate_tokens(master_video_md),
        "sb_banner_brief": sb_banner_brief,
        "sb_video_brief": sb_video_brief,
        "sp_video_brief": sp_video_brief,
        "reference_ad_ids": [w["ad_id"] for w in analyzed_winners[:3]],
    }
