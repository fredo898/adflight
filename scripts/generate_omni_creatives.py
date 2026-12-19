#!/usr/bin/env python3
"""Generate multi-shot Amazon Sponsored Brands & Sponsored Products Videos via Gemini Omni 1.2 Flash.

Uses the official `google-genai` SDK (`gemini-omni-1.2-flash` Interactions API) with:
  - Image-referenced R2V generation (binding brand product photography via natural language)
  - Bracketed timecode shot prompts (`[0-3s] ... [3-7s] ...`) derived from JuneYaooo/rea-video
    frame-by-frame decomposition of winning Amazon Sponsored Brands Video ads
  - Automatic `-an` audio stream stripping via ffmpeg for silent Sponsored Products Feature Videos.

Usage:
  export GEMINI_API_KEY="your-key"
  python scripts/generate_omni_creatives.py
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from google import genai
from google.genai import types

REPO_ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = REPO_ROOT / "frontend" / "public" / "demo"
MODEL_ID = "gemini-omni-1.2-flash"


JOBS = [
    {
        "name": "Moodclue — Gracie West Swedish Dish Cloth (15s SBV)",
        "output": DEMO_DIR / "moodclue-sbv-12s.mp4",
        "duration": "15s",
        "silent": False,
        "references": [
            DEMO_DIR / "moodclue-beaker-dip.jpg",
            DEMO_DIR / "moodclue-absorb-proof.jpg",
            DEMO_DIR / "moodclue-skillet-macro.jpg",
            DEMO_DIR / "moodclue-eco-kitchen.jpg",
        ],
        "prompt": (
            "A crisp, sunlit Scandinavian kitchen product commercial for Moodclue Gracie West Swedish Dishcloths, "
            "using the sage-green diamond-embossed botanical cellulose cloth from the first reference image, the marble "
            "espresso spill setup from the second image, the copper skillet from the third image, and the stacked pastel "
            "cloths from the fourth image as prop and environment references rather than literal starting frames. "
            "[0-3s] Extreme close-up of a hand dipping the folded sage-green botanical Swedish dishcloth into a 250ml "
            "graduated glass beaker of vivid blue water, rapidly wicking 150ml upward with zero drips when lifted. "
            "[3-7s] Fast match-cut to a hand sweeping the cloth across spilled dark espresso on white marble, absorbing "
            "every drop in one clean pass. "
            "[7-11s] Rapid cuts of hands scrubbing a copper skillet under running sink water with zero scratches, then "
            "polishing a chrome espresso machine streak-free and tossing four pastel cloths into a front-load washing machine. "
            "[11-15s] Sunlit marble counter hero stack of botanical dishcloths with clean upper-third on-screen text: "
            "'ABSORBS 20x · REPLACES 17 ROLLS'. Upbeat acoustic marimba percussion and crisp water foley. No dialogue."
        ),
    },
    {
        "name": "Moodclue — Silent 10s Sponsored Products Feature Video",
        "output": DEMO_DIR / "ASIN_B0GRACIE01_Absorbency-Proof.mp4",
        "duration": "10s",
        "silent": True,
        "references": [
            DEMO_DIR / "moodclue-beaker-dip.jpg",
            DEMO_DIR / "moodclue-absorb-proof.jpg",
        ],
        "prompt": (
            "Tight macro product demonstration in bright natural kitchen daylight featuring the sage-green botanical "
            "diamond-weave Swedish dishcloth from the first reference image and the marble counter from the second image. "
            "[0-5s] Close-up hand dips the cloth into a 250ml glass beaker of blue liquid and lifts it out completely "
            "drip-free as the liquid level drops rapidly, product filling 70% of the frame. "
            "[5-10s] Cut to tight macro hand wiping dark espresso off white marble in one effortless pass, wringing water "
            "out cleanly with one hand. No on-screen text, no logos, no dialogue."
        ),
    },
    {
        "name": "Healthy Earth Snacks — Variety Pack (15s SBV)",
        "output": DEMO_DIR / "healthy-earth-sbv-12s.mp4",
        "duration": "15s",
        "silent": False,
        "references": [
            DEMO_DIR / "healthy-earth-cascade-pour.jpg",
            DEMO_DIR / "healthy-earth-harvest-bowl.jpg",
            DEMO_DIR / "healthy-earth-workspace-pack.jpg",
        ],
        "prompt": (
            "High-speed commercial food cinematography for Healthy Earth Snacks using the kraft snack pouch and roasted "
            "nut-and-fruit mix from the reference images as prop and lighting references. "
            "[0-3s] High-speed slow-motion cascade of whole roasted almonds, cashews, walnuts, golden apricots, and "
            "raisins pouring from a matte kraft pouch into a ceramic bowl in warm morning sunlight. "
            "[3-8s] Fast cut to a hand opening a resealable kraft snack pouch at a modern oak workspace desk and grabbing "
            "a handful of trail mix. "
            "[8-15s] Overhead sunlit harvest table spread of variety pouches and bowls with clean upper-third text: "
            "'REAL WHOLE NUTS & SUN-DRIED FRUIT'. Warm acoustic guitar and crisp nut-pour foley. No dialogue."
        ),
    },
    {
        "name": "Everleaf Outdoor Gear — 28L Eco Pack (15s SBV)",
        "output": DEMO_DIR / "everleaf-sbv-12s.mp4",
        "duration": "15s",
        "silent": False,
        "references": [
            DEMO_DIR / "everleaf-rain-macro.jpg",
            DEMO_DIR / "everleaf-backpack.jpg",
            DEMO_DIR / "everleaf-hiker.jpg",
        ],
        "prompt": (
            "Dynamic outdoor adventure commercial for the Everleaf 28L Recycled Backpack using the moss-green ripstop "
            "fabric and backpack silhouette from the reference images. "
            "[0-3s] Extreme close-up of heavy alpine rain pouring onto the moss-green ripstop shell and waterproof black "
            "zipper, crystal droplets beading and bouncing right off. "
            "[3-9s] Fast gimbal tracking cuts of a hiker buckling the chest harness and climbing a misty pine ridge at "
            "golden hour wearing the moss-green 28L backpack. "
            "[9-15s] Wide mountain overlook hero reveal with clean upper-third text: '100% RECYCLED · STORMPROOF 28L'. "
            "Energetic percussive beat and rain/trail ambience. No dialogue."
        ),
    },
]


def main() -> int:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY environment variable is not set.", file=sys.stderr)
        return 1

    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=600_000))
    for job in JOBS:
        print(f"\n=== Generating: {job['name']} ===")
        input_parts = []
        for ref_path in job["references"]:
            if ref_path.is_file():
                uploaded = client.files.upload(file=str(ref_path))
                input_parts.append(
                    {
                        "type": "image",
                        "uri": uploaded.uri,
                        "mime_type": getattr(uploaded, "mime_type", None) or "image/jpeg",
                    }
                )
        input_parts.append({"type": "text", "text": job["prompt"]})

        interaction = client.interactions.create(
            model=MODEL_ID,
            input=input_parts,
            response_format={
                "type": "video",
                "delivery": "uri",
                "aspect_ratio": "16:9",
                "duration": job["duration"],
                "resolution": "720p",
            },
        )
        out_vid = interaction.output_video
        if not out_vid or not out_vid.uri:
            raise RuntimeError(f"No output_video returned for {job['name']}")

        raw_bytes = client.files.download(file=out_vid.uri)
        out_path: Path = job["output"]
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if job["silent"]:
            tmp_path = out_path.with_suffix(".with_audio.mp4")
            tmp_path.write_bytes(raw_bytes)
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(tmp_path), "-c:v", "copy", "-an", str(out_path)],
                check=True,
            )
            tmp_path.unlink(missing_ok=True)
        else:
            out_path.write_bytes(raw_bytes)
        print(f"Saved -> {out_path} ({out_path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
