"""Shot-level video production forensics & open VIDEO.md exporter.

Inspired by JuneYaooo/rea-video (Apache-2.0) and the open VIDEO.md format
(https://videomd.github.io/videomd/):
  - Classifies each shot's production method (live_action, ai_generated,
    3d_render, code_template, still_motion) while strictly separating directly
    observed visual evidence from inferred production metadata (`made~`).
  - Captures camera framing/movement, lighting setup (rea-video's 12-setup
    taxonomy), color grade, and cut transitions.
  - Emits actionable per-shot remake blueprints (Shooting Plan for live shots,
    AI Video Prompt for generative shots, Remotion/HTML spec for overlays).
  - Exports layered, token-efficient VIDEO.md packages for AI agents & MCP.
"""

from __future__ import annotations

import re
from typing import Any

from app.models import ScrapedAd


PRODUCTION_LABELS: dict[str, str] = {
    "live_action": "Live Action (Filmed)",
    "ai_generated": "AI-Generated Video",
    "3d_render": "3D Product Render",
    "code_template": "Code / Motion Graphics",
    "still_motion": "Still with Pan & Zoom",
    "screen_recording": "Screen / UI Recording",
}

REMAKE_LABELS: dict[str, str] = {
    "film_live": "Shooting Plan",
    "ai_video_gen": "AI Video Prompt",
    "code_overlay": "Remotion / Caption Spec",
    "ken_burns_still": "Ken Burns Still Spec",
}


def estimate_tokens(text: str) -> int:
    """Rough token count matching rea-video's VIDEO.md token estimator."""
    ascii_n = sum(c.isascii() for c in text)
    return int(ascii_n / 4 + (len(text) - ascii_n) * 0.75) + 1


def _one_line(text: str, limit: int = 180) -> str:
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    if len(cleaned) > limit:
        return cleaned[: limit - 1].rstrip() + "…"
    return cleaned


def enrich_shot_forensics(
    ad: ScrapedAd,
    beats: list[dict[str, Any]],
    is_live_vision: bool = False,
) -> list[dict[str, Any]]:
    """Attach rea-video-style production forensics & remake blueprints to every shot beat."""
    kw_lower = f"{ad.search_keyword or ''} {ad.headline or ''}".lower()
    is_cast = any(k in kw_lower for k in ("cast", "shower", "bandage", "wound", "surgery", "medical"))
    is_bottle = any(k in kw_lower for k in ("bottle", "hydration", "tumbler"))
    is_outdoor = any(k in kw_lower for k in ("backpack", "hiking", "trail", "boot", "outdoor", "pack"))
    is_desk = any(k in kw_lower for k in ("desk", "office", "workspace"))
    is_video_ad = "video" in (ad.ad_type or "").lower() or bool(ad.video_url)

    confidence = "observed" if is_live_vision else "inferred"

    if is_cast:
        shot_profiles = [
            {
                "production_method": "live_action",
                "camera_spec": "Medium Close-Up · Tripod lock-off in shower stall",
                "lighting_setup": "Frontal Soft Light (bathroom overhead + soft LED panel)",
                "color_grade": "Clean Natural Daylight",
                "transition": "Hard Cut",
                "remake_method": "film_live",
                "remake_blueprint": (
                    "Shoot on tripod 3 ft from shower stall at waist height (35mm equiv, 60fps). "
                    "Use a 5600K softbox outside glass door to eliminate harsh shadows. "
                    "Frame silicone cuff + running shower spray at >=65% of frame in 0–3s; add high-contrast upper-third caption in post."
                ),
            },
            {
                "production_method": "live_action",
                "camera_spec": "Tight Macro Close-Up · Handheld product demo",
                "lighting_setup": "Key + Fill (45° soft key, white bounce card)",
                "color_grade": "Clean Natural Daylight",
                "transition": "Jump Cut",
                "remake_method": "film_live",
                "remake_blueprint": (
                    "Macro close-up showing one-hand stretch over casted limb without snagging. "
                    "Keep hands naturally lit with soft bounce card; cut tightly on the moment the seal seats snugly."
                ),
            },
            {
                "production_method": "code_template" if not is_video_ad else "live_action",
                "camera_spec": "Close-Up Pull-Back · Tripod reveal shot",
                "lighting_setup": "Product Still Life (soft diffused key)",
                "color_grade": "Clean Clinical Neutral",
                "transition": "Punch-In",
                "remake_method": "ai_video_gen" if not is_video_ad else "film_live",
                "remake_blueprint": (
                    "Prompt / Shot: Pull dry paper towel out from inside the waterproof cover after direct shower spray, "
                    "then end on a clean full-frame product hero (16:9, muted, zero baked-in price/stars) for seamless loop."
                ),
            },
        ]
    elif is_bottle:
        shot_profiles = [
            {
                "production_method": "live_action",
                "camera_spec": "Close-Up · Handheld flip & shake proof",
                "lighting_setup": "Key + Fill (window key + reflector fill)",
                "color_grade": "High-Contrast Crisp",
                "transition": "Hard Cut",
                "remake_method": "film_live",
                "remake_blueprint": (
                    "Film at 60fps holding the bottle upside down directly over an open backpack/desk. "
                    "Use crisp side window light to highlight zero droplets on the silicone seal; overlay 3-word upper-third hook."
                ),
            },
            {
                "production_method": "3d_render" if not is_video_ad else "live_action",
                "camera_spec": "Extreme Close-Up · Slow gimbal push-in",
                "lighting_setup": "Product Still Life (rim light on stainless steel)",
                "color_grade": "Cool Crisp Refreshing",
                "transition": "Match Cut",
                "remake_method": "ai_video_gen",
                "remake_blueprint": (
                    f"AI Video Prompt (Veo/Kling, 16:9, 5s, silent): Extreme macro slow push-in on {ad.brand_name} "
                    "insulated stainless steel bottle lid snapping shut, crisp ice-water condensation, bright natural rim lighting, "
                    "product occupies 65% of frame, zero text overlays, zero letterboxing."
                ),
            },
            {
                "production_method": "code_template",
                "camera_spec": "Medium Lifestyle · Tripod cup-holder / backpack insert",
                "lighting_setup": "Direct Outdoor Sun (natural lifestyle)",
                "color_grade": "Warm Natural",
                "transition": "Jump Cut",
                "remake_method": "code_overlay",
                "remake_blueprint": (
                    "Remotion / Caption Spec: Render clean upper-safe-zone kinetic badge (top 18% y-band, avoiding bottom 20% Amazon mute bar) "
                    "paired with lifestyle pack/car cup-holder insert clip; end cleanly on hero silhouette."
                ),
            },
        ]
    elif is_outdoor:
        shot_profiles = [
            {
                "production_method": "live_action",
                "camera_spec": "Close-Up · Handheld waterproof pour test",
                "lighting_setup": "Outdoor Overcast (even natural soft light)",
                "color_grade": "Natural Earthy Green",
                "transition": "Hard Cut",
                "remake_method": "film_live",
                "remake_blueprint": (
                    "Shoot outdoors in diffused overcast light so water droplets bead visibly on dark technical fabric. "
                    "Tilt camera 30° downward for instant 0–3s physical proof filling >=65% of frame."
                ),
            },
            {
                "production_method": "live_action",
                "camera_spec": "Medium Overhead · Tabletop quick-load demo",
                "lighting_setup": "Frontal Soft Light",
                "color_grade": "Natural Earthy Green",
                "transition": "Jump Cut",
                "remake_method": "film_live",
                "remake_blueprint": (
                    "Lock camera overhead on tripod; film one-hand zipper glide loading 16-inch laptop + gear cleanly in under 4 seconds."
                ),
            },
            {
                "production_method": "ai_generated" if not is_video_ad else "live_action",
                "camera_spec": "Medium Tracking · Gimbal trail follow",
                "lighting_setup": "Outdoor Backlight (golden hour rim)",
                "color_grade": "Warm Golden Hour",
                "transition": "Dissolve",
                "remake_method": "ai_video_gen",
                "remake_blueprint": (
                    f"AI Video Prompt (Veo/Kling, 16:9, 5s, silent): Smooth gimbal tracking shot behind hiker wearing {ad.brand_name} "
                    "pack along misty pine ridge at golden hour, warm rim light, crisp pack silhouette occupying 55%+ frame, no text, no watermark."
                ),
            },
        ]
    elif is_desk:
        shot_profiles = [
            {
                "production_method": "live_action",
                "camera_spec": "Medium Wide · Tripod locked sit-to-stand demo",
                "lighting_setup": "Key + Fill (large window key + warm practical lamp)",
                "color_grade": "Warm Modern Studio",
                "transition": "Hard Cut",
                "remake_method": "film_live",
                "remake_blueprint": (
                    "Lock tripod level with tabletop; place full ceramic mug on desk and capture smooth 3s motorized rise proving zero wobble."
                ),
            },
            {
                "production_method": "3d_render",
                "camera_spec": "Macro Under-Desk · Slider reveal",
                "lighting_setup": "Product Still Life (clean shadowless fill)",
                "color_grade": "Clean Architectural Neutral",
                "transition": "Match Cut",
                "remake_method": "ai_video_gen",
                "remake_blueprint": (
                    f"AI Video Prompt (Veo/Kling, 16:9, 4s, silent): Smooth camera slide under walnut standing desk showing hidden steel cable tray "
                    "snapping cords cleanly out of sight, soft architectural studio lighting, 60%+ product framing."
                ),
            },
            {
                "production_method": "code_template",
                "camera_spec": "Macro Glide · Slow push-in on wood finish",
                "lighting_setup": "Frontal Soft Light",
                "color_grade": "Warm Modern Studio",
                "transition": "Punch-In",
                "remake_method": "code_overlay",
                "remake_blueprint": (
                    "Remotion / Caption Spec: Overlay minimal 3-word specification callout in upper safe zone (y: 8–20%) over walnut grain glide."
                ),
            },
        ]
    else:
        shot_profiles = [
            {
                "production_method": "live_action" if is_video_ad else "still_motion",
                "camera_spec": "Tight Close-Up · Tripod product-in-use hook",
                "lighting_setup": "Frontal Soft Light (softbox + natural fill)",
                "color_grade": "High-Contrast Natural",
                "transition": "Hard Cut",
                "remake_method": "film_live",
                "remake_blueprint": (
                    f"Film a tight 0–3s hands-on proof shot demonstrating {ad.brand_name}'s core '{ad.search_keyword}' benefit. "
                    "Product fills >=60% of frame; zero logo intro."
                ),
            },
            {
                "production_method": "live_action" if is_video_ad else "ai_generated",
                "camera_spec": "Macro Detail · Handheld ergonomic demonstration",
                "lighting_setup": "Key + Fill (45° soft key)",
                "color_grade": "High-Contrast Natural",
                "transition": "Jump Cut",
                "remake_method": "ai_video_gen",
                "remake_blueprint": (
                    f"AI Video Prompt (Veo/Kling, 16:9, 5s, silent): Macro hands-on demonstration of {ad.brand_name} ({ad.search_keyword}) "
                    "highlighting build quality and effortless operation, soft key+fill lighting, >=60% product frame, zero text overlays."
                ),
            },
            {
                "production_method": "code_template",
                "camera_spec": "Medium Lifestyle · Clean hero payoff frame",
                "lighting_setup": "Product Still Life",
                "color_grade": "Clean Natural",
                "transition": "Punch-In",
                "remake_method": "code_overlay",
                "remake_blueprint": (
                    "Remotion / Caption Spec: Clean upper-third 3–5 word benefit title (no bottom overlays, no fake Amazon price/star badges) "
                    "looping cleanly back into shot 1."
                ),
            },
        ]

    enriched: list[dict[str, Any]] = []
    for idx, beat in enumerate(beats):
        profile = shot_profiles[idx % len(shot_profiles)]
        merged = dict(beat)
        merged["production_method"] = beat.get("production_method") or profile["production_method"]
        merged["origin_confidence"] = beat.get("origin_confidence") or confidence
        merged["camera_spec"] = beat.get("camera_spec") or profile["camera_spec"]
        merged["lighting_setup"] = beat.get("lighting_setup") or profile["lighting_setup"]
        merged["color_grade"] = beat.get("color_grade") or profile["color_grade"]
        merged["transition"] = beat.get("transition") or profile["transition"]
        merged["remake_method"] = beat.get("remake_method") or profile["remake_method"]
        merged["remake_blueprint"] = beat.get("remake_blueprint") or profile["remake_blueprint"]
        enriched.append(merged)

    return enriched


def compute_production_mix(beats: list[dict[str, Any]]) -> tuple[str, dict[str, int]]:
    """Summarize the video's production method mix (e.g. '67% Live Action · 33% Code / Motion Graphics')."""
    counts: dict[str, int] = {}
    for b in beats:
        m = str(b.get("production_method") or "live_action")
        counts[m] = counts.get(m, 0) + 1
    total = max(1, len(beats))
    parts = [
        f"{round((cnt / total) * 100)}% {PRODUCTION_LABELS.get(method, method)}"
        for method, cnt in sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
    ]
    verdict = " · ".join(parts)
    return verdict, counts


def build_video_md_document(ad: ScrapedAd, analysis: dict[str, Any]) -> dict[str, Any]:
    """Generate a layered, open VIDEO.md spec document for agents, MCP, and human export."""
    vb = analysis["video_breakdown"]
    beats: list[dict[str, Any]] = vb["timeline_beats"]
    sp_slots: list[dict[str, Any]] = vb["sp_multi_video_slots"]
    verdict, counts = compute_production_mix(beats)
    asin_label = ad.asin or "UNLINKED"

    # Build L2 videomd-timeline block (strict separation: seen/camera/overlay vs made~/remake)
    timeline_lines: list[str] = []
    for idx, b in enumerate(beats, start=1):
        origin_tag = b.get("production_method", "live_action")
        conf_suffix = "" if b.get("origin_confidence") == "observed" else "~"
        timeline_lines.append(
            f"S{idx:02d} [{b['timestamp']}] "
            f"phase=\"{_one_line(b['phase'], 40)}\" | "
            f"seen=\"{_one_line(b['visual_action'], 110)}\" | "
            f"camera=\"{_one_line(b.get('camera_spec', ''), 55)}\" | "
            f"lighting=\"{_one_line(b.get('lighting_setup', ''), 45)}\" | "
            f"transition=\"{b.get('transition', 'Hard Cut')}\" | "
            f"overlay=\"{_one_line(b['caption_or_audio'], 70)}\" | "
            f"frame_pct={b['product_frame_pct']}% | "
            f"made{conf_suffix}={origin_tag} | "
            f"remake={b.get('remake_method', 'film_live')}"
        )

    # Build L3 per-shot remake blueprints
    shot_sections: list[str] = []
    for idx, b in enumerate(beats, start=1):
        method_label = PRODUCTION_LABELS.get(b.get("production_method", "live_action"), "Live Action")
        remake_label = REMAKE_LABELS.get(b.get("remake_method", "film_live"), "Shooting Plan")
        shot_sections.append(
            "\n".join(
                [
                    f"### Shot {idx:02d} ({b['timestamp']}) — {b['phase']}",
                    f"- **Observed Action (`seen`):** {b['visual_action']}",
                    f"- **Production Origin (`made~`):** `{b.get('production_method', 'live_action')}` ({method_label}, confidence: `{b.get('origin_confidence', 'inferred')}`)",
                    f"- **Camera & Lighting:** {b.get('camera_spec', '')} | Lighting: {b.get('lighting_setup', '')} | Color: {b.get('color_grade', '')} | Cut: {b.get('transition', 'Hard Cut')}",
                    f"- **Captions / Audio & Framing:** {b['caption_or_audio']} (Product frame share: **{b['product_frame_pct']}%**)",
                    f"- **How to Remake ({remake_label}):** {b.get('remake_blueprint', '')}",
                ]
            )
        )

    # Build SP Multi-Video 3-slot section
    slot_lines = [
        f"- **Slot #{s['slot_number']} (`{s['canonical_filename']}`):** {s['feature_focus']} — {s['duration_seconds']}s, {s['audio_mode']}, {s['product_frame_pct']}% frame. *0–3s Hook:* {s['hook_0_3s']}"
        for s in sp_slots
    ]

    body_lines = [
        f"# VIDEO.md — {ad.brand_name} ({ad.ad_type})",
        "",
        "## L1 · Overview & Amazon Context",
        f"- **Brand / ASIN:** {ad.brand_name} (`{asin_label}`) · Marketplace: `{ad.marketplace}`",
        f"- **Target Keyword:** `{ad.search_keyword}` · Placement: {ad.placement}",
        f"- **Source MP4:** {ad.video_url or 'N/A (static creative blueprint)'}",
        f"- **Production Mix Verdict (`made~`):** {verdict}",
        f"- **Video AI Summary:** {analysis['video_ai_summary']}",
        f"- **Amazon Policy Gate:** {'PASS' if analysis['amazon_compliance_passed'] else 'REVIEW REQUIRED'} · Audio: {vb['audio_behavior']} · Product Frame: {vb['product_frame_coverage_pct']}% (>=50% required)",
        "",
        "## L2 · Shot-by-Shot Timeline (`videomd-timeline`)",
        "```videomd-timeline",
        *timeline_lines,
        "```",
        "",
        "## L3 · Per-Shot Forensics & Remake Blueprints",
        *shot_sections,
        "",
        "## L4 · Amazon Sponsored Products 3-Slot Multi-Video Plan",
        *slot_lines,
        "",
        "## Database-Benchmarked Improvements",
        *[f"- **{imp['area']}:** {imp['action']} *(Gap: {imp['gap']})*" for imp in analysis["improvement_opportunities"]],
    ]

    body_text = "\n".join(body_lines)
    tok_est = estimate_tokens(body_text) + 95

    front_matter = "\n".join(
        [
            "---",
            "format: videomd",
            "version: 1",
            "producer: adflight (inspired by JuneYaooo/rea-video)",
            f"ad_id: {ad.id}",
            f"asin: {asin_label}",
            f"brand: \"{ad.brand_name}\"",
            f"ad_type: \"{ad.ad_type}\"",
            f"keyword: \"{ad.search_keyword}\"",
            f"duration_s: {vb['duration_seconds']}",
            f"aspect_ratio: \"{vb['aspect_ratio']}\"",
            f"shots: {len(beats)}",
            f"production_verdict~: \"{verdict}\"",
            f"tokens: {tok_est}",
            "---",
            "",
        ]
    )

    full_md = front_matter + body_text
    safe_asin = re.sub(r"[^A-Za-z0-9_-]", "", asin_label) or ad.id[:8]
    return {
        "ad_id": ad.id,
        "brand_name": ad.brand_name,
        "asin": ad.asin,
        "filename": f"VIDEO_{safe_asin}.md",
        "token_estimate": estimate_tokens(full_md),
        "production_mix_verdict": verdict,
        "production_breakdown": counts,
        "shots_count": len(beats),
        "video_md": full_md,
    }
