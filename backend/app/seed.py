"""Idempotent demo workspace seeding (Everleaf, Nexora, Verde) for instant preview."""

from __future__ import annotations

import hashlib
from sqlalchemy.orm import Session

from app.models import (
    BrandAsset,
    CreativeThread,
    CreativeVariant,
    ScrapedAd,
    SplitTest,
    ThreadMessage,
    WorkspaceState,
)


def _hash(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def seed_database(db: Session) -> None:
    """Populate realistic Amazon Sponsored Ads demo records if database is empty."""
    if db.query(WorkspaceState).first() is None:
        db.add(
            WorkspaceState(
                id=1,
                workspace_name="Everleaf x Northstar Agency",
                ai_credits=2450,
                plan_name="Agency Growth",
            )
        )
        db.commit()

    if db.query(ScrapedAd).count() == 0:
        demo_ads = [
            ScrapedAd(
                dedup_hash=_hash("seed-everleaf-sb"),
                asin="B0EVR1PACK",
                ad_type="Sponsored Brand",
                brand_name="Everleaf Outdoor Gear",
                headline="Sustainable Performance. Built to Last.",
                subheadline="Engineered for endurance. Designed for tomorrow.",
                cta_text="Shop Store",
                search_keyword="eco-friendly hiking backpack",
                marketplace="US",
                placement="Top of Search",
                image_url="/demo/everleaf-backpack.jpg",
                landing_url="https://amazon.com/stores/everleaf",
                rating=4.8,
                review_count=1920,
                price_display="$128.00",
                quality_score=96,
                tags=["sponsored-brand", "eco", "sustainable", "backpack"],
                apify_run_id="apify_seed_001",
            ),
            ScrapedAd(
                dedup_hash=_hash("seed-nexora-sb"),
                asin="B0NXR2DESK",
                ad_type="Sponsored Brand",
                brand_name="Nexora Workspace",
                headline="Work from Anywhere. Perform Everywhere.",
                subheadline="Ergonomic setups for focus, comfort, and results.",
                cta_text="Explore Setup",
                search_keyword="ergonomic standing desk",
                marketplace="US",
                placement="Top of Search",
                image_url="/demo/nexora-desk.jpg",
                landing_url="https://amazon.com/stores/nexora",
                rating=4.7,
                review_count=1140,
                price_display="$349.00",
                quality_score=93,
                tags=["sponsored-brand", "ergonomic", "workspace"],
                apify_run_id="apify_seed_001",
            ),
            ScrapedAd(
                dedup_hash=_hash("seed-verde-sd"),
                asin="B0VRD3FUEL",
                ad_type="Sponsored Display",
                brand_name="Verde Fuel",
                headline="Fuel Your Day Naturally.",
                subheadline="Clean energy. Sharp mind. No crash.",
                cta_text="Shop Now",
                search_keyword="insulated stainless water bottle",
                marketplace="US",
                placement="Product Detail Sidebar",
                image_url="/demo/green-bottle.jpg",
                landing_url="https://amazon.com/dp/B0VRD3FUEL",
                rating=4.6,
                review_count=2640,
                price_display="$38.50",
                quality_score=91,
                tags=["sponsored-display", "natural", "hydration"],
                apify_run_id="apify_seed_002",
            ),
            ScrapedAd(
                dedup_hash=_hash("seed-timber-sp"),
                asin="B0TMB4BOOT",
                ad_type="Sponsored Products",
                brand_name="Timbercrest Trail",
                headline="All-Terrain Waterproof Hiking Boot",
                subheadline="Vibram grip outsole with recycled merino lining for rugged mountain trails.",
                cta_text="Shop Now",
                search_keyword="waterproof hiking boots",
                marketplace="US",
                placement="Search Results Row 1",
                image_url="/demo/hiking-boot.jpg",
                landing_url="https://amazon.com/dp/B0TMB4BOOT",
                rating=4.9,
                review_count=845,
                price_display="$164.00",
                quality_score=89,
                tags=["sponsored-products", "rugged", "footwear"],
                apify_run_id="apify_seed_002",
            ),
        ]
        db.add_all(demo_ads)
        db.commit()

    if db.query(BrandAsset).count() == 0:
        demo_assets = [
            BrandAsset(
                id="asset-hiking-boot",
                title="Trail Boot — Granite Rock Hero",
                brand_name="Everleaf Outdoor Gear",
                asset_type="Product Photo",
                mime_type="image/jpeg",
                file_url="/demo/hiking-boot.jpg",
                width=1024,
                height=1024,
                uploaded_by="Maya Lin (Brand)",
                tags=["product", "footwear", "outdoor"],
            ),
            BrandAsset(
                id="asset-green-bottle",
                title="Heritage Thermal Bottle — Matte Green",
                brand_name="Everleaf Outdoor Gear",
                asset_type="Product Photo",
                mime_type="image/jpeg",
                file_url="/demo/green-bottle.jpg",
                width=1024,
                height=1024,
                uploaded_by="Maya Lin (Brand)",
                tags=["product", "hydration", "emerald"],
            ),
            BrandAsset(
                id="asset-alpine-video",
                title="Alpine Ridge B-Roll Cutdown",
                brand_name="Everleaf Outdoor Gear",
                asset_type="Video",
                mime_type="video/mp4",
                file_url="/demo/alpine-peaks.jpg",
                duration_seconds=16,
                width=1920,
                height=1080,
                uploaded_by="Devon Brooks (Agency)",
                tags=["video", "scenery", "sbv"],
            ),
            BrandAsset(
                id="asset-everleaf-pack",
                title="Everleaf 28L Eco Pack — Studio Moss",
                brand_name="Everleaf Outdoor Gear",
                asset_type="Lifestyle",
                mime_type="image/jpeg",
                file_url="/demo/everleaf-backpack.jpg",
                width=1024,
                height=1024,
                uploaded_by="Devon Brooks (Agency)",
                tags=["hero", "backpack", "eco"],
            ),
        ]
        db.add_all(demo_assets)
        db.commit()

    if db.query(CreativeVariant).count() == 0:
        var_a = CreativeVariant(
            id="creative-var-a",
            batch_id="batch-everleaf-q4",
            variant_label="Variant A",
            ad_type="Sponsored Brand",
            brand_name="Everleaf Outdoor Gear",
            headline="Carry Light. Go Far.",
            body_copy="Thoughtful design for every adventure.",
            cta_text="Shop Trail Packs",
            prompt_used="Create a Sponsored Brand ad for an eco-friendly backpack in a rugged outdoor lifestyle setting. Hero product, natural scenery, trustworthy and premium tone.",
            provider="mock",
            model_name="adflight-mock-studio-v1",
            image_url="/demo/everleaf-backpack.jpg",
            reference_ad_ids=[],
            asset_ids=["asset-everleaf-pack"],
            approval_status="approved",
            datadoe_creative_id="amzn_sb_cr_varA91",
            credits_spent=25,
        )
        var_b = CreativeVariant(
            id="creative-var-b",
            batch_id="batch-everleaf-q4",
            variant_label="Variant B",
            ad_type="Sponsored Brand",
            brand_name="Everleaf Outdoor Gear",
            headline="Built for the Wild. Made for You.",
            body_copy="Durable. Sustainable. Dependable.",
            cta_text="Explore Outdoor",
            prompt_used="Create a Sponsored Brand ad for an eco-friendly backpack in a rugged outdoor lifestyle setting. Hero product, natural scenery, trustworthy and premium tone.",
            provider="mock",
            model_name="adflight-mock-studio-v1",
            image_url="/demo/everleaf-hiker.jpg",
            reference_ad_ids=[],
            asset_ids=["asset-everleaf-pack", "asset-alpine-video"],
            approval_status="approved",
            datadoe_creative_id="amzn_sb_cr_varB42",
            credits_spent=25,
        )
        db.add_all([var_a, var_b])
        db.commit()

        # Seed rich collaborative brand & agency discussion thread
        thread = CreativeThread(
            id="thread-everleaf-hero",
            creative_id=var_b.id,
            title="Everleaf Q4 Sponsored Brand — Lifestyle Framing & Amazon Copy Sign-Off",
            topic="Creative Direction",
            status="approved",
            brand_stakeholder="Maya Lin (Everleaf Brand Lead)",
            agency_lead="Devon Brooks (Northstar Creative Director)",
        )
        db.add(thread)
        db.flush()

        messages = [
            ThreadMessage(
                thread_id=thread.id,
                author_name="Devon Brooks (Northstar Agency)",
                author_role="agency",
                body="Uploaded Variant B with the ridge hiker perspective so shoppers immediately feel the 28L pack scale on mobile Top-of-Search. Kept headline under 36 chars for clean 2-line wrapping.",
                pin_x=66.0,
                pin_y=48.0,
                pin_label="Hiker pack scale",
                decision_tag="note",
            ),
            ThreadMessage(
                thread_id=thread.id,
                author_name="Maya Lin (Everleaf Brand)",
                author_role="brand",
                body="Love the golden hour alpine palette — matches our Royal Green & Warm Ivory brand book. Can we verify 'Sustainable' passes Amazon Sponsored Brands moderation without needing a Climate Pledge badge?",
                pin_x=24.0,
                pin_y=28.0,
                pin_label="Headline claim check",
                decision_tag="request_changes",
            ),
            ThreadMessage(
                thread_id=thread.id,
                author_name="AdFlight Compliance Bot",
                author_role="compliance",
                body="Checked Amazon Sponsored Brands creative policy: 'Sustainable' is permissible when the destination ASIN product detail page substantiates recycled material composition (Everleaf 28L lists 100% recycled nylon). Headline length 33/50 chars — PASS.",
                pin_x=24.0,
                pin_y=28.0,
                pin_label="Policy verified",
                decision_tag="suggestion",
            ),
            ThreadMessage(
                thread_id=thread.id,
                author_name="Maya Lin (Everleaf Brand)",
                author_role="brand",
                body="Awesome, thanks for the quick substantiation check. Approved to push via DataDoe into our Exact Match SB split test against Variant A!",
                decision_tag="approved",
            ),
        ]
        db.add_all(messages)

        split_test = SplitTest(
            id="split-everleaf-q4",
            name="Everleaf 28L Pack — Studio Pack vs Hiker Lifestyle",
            campaign_name="SB | Eco Backpacks | Top of Search",
            datadoe_campaign_id="dd_cmp_everleaf_sb_01",
            status="active",
            variant_a_id=var_a.id,
            variant_b_id=var_b.id,
            a_impressions=42800,
            a_ctr=0.42,
            a_cvr=12.1,
            a_roas=4.32,
            b_impressions=43950,
            b_ctr=0.58,
            b_cvr=15.7,
            b_roas=6.18,
            winner="variant_b",
            confidence_level=95,
        )
        db.add(split_test)
        db.commit()
