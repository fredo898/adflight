"""End-to-end API tests for AdFlight FastAPI backend."""

from __future__ import annotations

import os
from pathlib import Path
import tempfile

# Isolate test database before importing app
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp.name}"
os.environ["AI_DEFAULT_PROVIDER"] = "mock"
os.environ["DATADOE_MODE"] = "mock"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def test_full_creative_pipeline():
    with TestClient(app) as client:
        # 1. Health & Workspace overview seeded
        health = client.get("/health")
        assert health.status_code == 200
        overview = client.get("/api/v1/workspace").json()
        assert overview["ai_credits"] == 2450
        assert overview["counts"]["ads"] >= 4
        assert overview["counts"]["assets"] >= 4

        # 2. Apify scrape + deduplication check (metered: 10 tokens per scrape)
        scrape = client.post(
            "/api/v1/ads/scrape",
            json={"search_keyword": "camp lantern", "marketplace": "US", "max_items": 3},
        )
        assert scrape.status_code == 200
        scrape_data = scrape.json()
        assert scrape_data["cleaned_inserted_count"] == 3
        assert scrape_data["duplicates_skipped"] == 0
        assert scrape_data["tokens_spent"] == 10
        assert scrape_data["remaining_tokens"] == 2440

        # Re-scraping same keyword skips duplicates cleanly (10 tokens)
        scrape_again = client.post(
            "/api/v1/ads/scrape",
            json={"search_keyword": "camp lantern", "marketplace": "US", "max_items": 3},
        )
        assert scrape_again.json()["duplicates_skipped"] == 3
        assert scrape_again.json()["remaining_tokens"] == 2430

        # 3. Direct Apify raw webhook ingestion & HTML stripping
        ingest = client.post(
            "/api/v1/ads/ingest-apify",
            json={
                "search_keyword": "trail jacket",
                "marketplace": "US",
                "items": [
                    {
                        "asin": "B0TEST9999",
                        "brand": "<b>RidgeLine</b>",
                        "headline": "  Ultra-Light   Rain Shell  ",
                        "description": "<p>Packable gore-tex comfort.</p>",
                        "adType": "Sponsored Brand",
                        "stars": 4.9,
                        "reviewsCount": 210,
                        "price": {"value": 199, "currency": "$"},
                    },
                    {
                        "asin": "B0TEST9999",
                        "brand": "RidgeLine",
                        "headline": "Ultra-Light Rain Shell",
                        "adType": "Sponsored Brand",
                    },
                ],
            },
        )
        assert ingest.status_code == 200
        ad = ingest.json()["ads"][0]
        assert ad["brand_name"] == "RidgeLine"
        assert ad["headline"] == "Ultra-Light Rain Shell"
        assert ad["price_display"] == "$199"

        # 3b. Brand filtering & Video AI + Database Benchmark teardown
        by_brand = client.get("/api/v1/ads?brand=RidgeLine")
        assert by_brand.status_code == 200
        assert len(by_brand.json()) == 1
        analysis = client.get(f"/api/v1/ads/{ad['id']}/analysis")
        assert analysis.status_code == 200
        a_data = analysis.json()
        assert a_data["database_corpus"]["total_videos_indexed"] >= 1
        assert len(a_data["database_comparisons"]) == 4
        assert len(a_data["improvement_opportunities"]) == 3
        assert len(a_data["video_breakdown"]["timeline_beats"]) == 3
        assert len(a_data["video_breakdown"]["sp_multi_video_slots"]) == 3

        ai_scan = client.post(f"/api/v1/ads/{ad['id']}/video-ai-analyze")
        assert ai_scan.status_code == 200
        scan_json = ai_scan.json()
        assert len(scan_json["visual_elements_detected"]) >= 3
        assert scan_json["video_breakdown"]["production_mix_verdict"]
        assert scan_json["video_breakdown"]["timeline_beats"][0]["production_method"]
        assert scan_json["video_breakdown"]["timeline_beats"][0]["remake_blueprint"]

        # 3c. Open VIDEO.md layered export (JSON + raw markdown + MCP tool)
        vmd_json = client.get(f"/api/v1/ads/{ad['id']}/video-md")
        assert vmd_json.status_code == 200
        assert "format: videomd" in vmd_json.json()["video_md"]
        assert "videomd-timeline" in vmd_json.json()["video_md"]

        vmd_raw = client.get(f"/api/v1/ads/{ad['id']}/video-md?raw=true")
        assert vmd_raw.status_code == 200
        assert "text/markdown" in vmd_raw.headers["content-type"]
        assert "format: videomd" in vmd_raw.text

        mcp_vmd = client.post(
            "/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "get_ad_video_md", "arguments": {"ad_id": ad["id"]}},
            },
        )
        assert mcp_vmd.status_code == 200
        assert "format: videomd" in mcp_vmd.json()["result"]["content"][0]["text"]

        # 4. Brand asset upload
        upload = client.post(
            "/api/v1/assets/upload",
            files={"file": ("hero-pack.png", b"\x89PNG\r\n\x1a\nfakebytes", "image/png")},
            data={"title": "Hero Pack Studio", "asset_type": "Product Photo", "tags": "pack,studio"},
        )
        assert upload.status_code == 200
        asset_id = upload.json()["id"]

        # 5. AI Studio generation: static Sponsored Brand = 0 tokens (included in $1/mo)
        gen = client.post(
            "/api/v1/studio/generate",
            json={
                "prompt": "Create a rugged eco-friendly outdoor backpack Sponsored Brand ad.",
                "brand_name": "Everleaf Outdoor Gear",
                "ad_type": "Sponsored Brand",
                "asset_ids": [asset_id],
                "num_variants": 2,
            },
        )
        assert gen.status_code == 200
        gen_data = gen.json()
        assert gen_data["credits_spent"] == 0
        assert gen_data["remaining_credits"] == 2430
        assert len(gen_data["variants"]) == 2
        creative_id = gen_data["variants"][0]["id"]

        # 5b. AI Studio Video Asset Production = 50 tokens ($5.00, 80%+ margin)
        gen_vid = client.post(
            "/api/v1/studio/generate",
            json={
                "prompt": "Produce a 15s silent-first Sponsored Brands Video showing waterproof backpack shell.",
                "brand_name": "Everleaf Outdoor Gear",
                "ad_type": "Sponsored Brands Video",
                "asset_ids": [asset_id],
                "num_variants": 1,
            },
        )
        assert gen_vid.status_code == 200
        assert gen_vid.json()["credits_spent"] == 50
        assert gen_vid.json()["remaining_credits"] == 2380

        # 5c. $1/mo Billing Summary (80%+ margin) & Prepaid Token Top-Up
        bill = client.get("/api/v1/billing/summary")
        assert bill.status_code == 200
        b_data = bill.json()
        assert b_data["base_plan_monthly_usd"] == 1.0
        assert b_data["tokens_charged_only_for"] == ["scraping", "video_asset"]
        assert b_data["realized_net_margin_pct"] >= 80.0

        topup = client.post("/api/v1/billing/topup", json={"pack_id": "growth_50"})
        assert topup.status_code == 200
        assert topup.json()["tokens_added"] == 500
        assert topup.json()["remaining_tokens"] == 2880

        # 5d. 1-Button Amazon Ads Onboarding (DataDoe Branded Approval Token + Direct LwA)
        start_conn = client.post(
            "/api/v1/amazon/connect/start",
            json={"brand_name": "Rivit Test Brand", "region": "NA", "marketplace": "US", "provider": "datadoe"},
        )
        assert start_conn.status_code == 200
        s_data = start_conn.json()
        assert s_data["provider"] == "datadoe"
        assert "approval_token=" in s_data["authorization_url"]

        comp_conn = client.post(
            "/api/v1/amazon/connect/complete",
            json={
                "brand_name": "Rivit Test Brand",
                "region": "NA",
                "marketplace": "US",
                "approval_token": s_data["approval_token"],
                "state": s_data["state"],
                "provider": "datadoe",
            },
        )
        assert comp_conn.status_code == 200
        assert comp_conn.json()["status"] == "connected"
        assert len(client.get("/api/v1/amazon/accounts").json()) >= 2

        # 6. Public Shareable Review Link (Approve / Not Approved)
        share_token = gen_data["variants"][0]["share_token"]
        pub_get = client.get(f"/api/v1/review/{share_token}")
        assert pub_get.status_code == 200
        assert pub_get.json()["id"] == creative_id

        pub_reject = client.post(
            f"/api/v1/review/{share_token}/decision",
            json={"decision": "not_approved", "reviewer_name": "Maya (Brand)", "reviewer_note": "Try school angle"},
        )
        assert pub_reject.status_code == 200
        assert pub_reject.json()["approval_status"] == "not_approved"

        # Rejected creative blocked from pushing when require_approval=True
        blocked = client.post(
            "/api/v1/amazon/publish",
            json={"creative_id": creative_id, "campaign_id": "cmp_bottle_school_01", "require_approval": True},
        )
        assert blocked.status_code == 409

        # Approve via share link -> now publish succeeds
        pub_approve = client.post(
            f"/api/v1/review/{share_token}/decision",
            json={"decision": "approved", "reviewer_name": "Maya (Brand)"},
        )
        assert pub_approve.status_code == 200
        assert pub_approve.json()["approval_status"] == "approved"

        # 7. Publish approved creative to Amazon Ads (white-labeled route)
        publish = client.post(
            "/api/v1/amazon/publish",
            json={
                "creative_id": creative_id,
                "campaign_id": "cmp_bottle_school_01",
                "require_approval": True,
            },
        )
        assert publish.status_code == 200
        pub_data = publish.json()
        assert pub_data["status"] == "accepted_for_moderation"
        assert "stage1_assetLibraryRegistration" in pub_data["request_payload"]
        assert "stage2_amazonAdsMutation" in pub_data["request_payload"]

        # 7a. Keyword-to-Creative mismatch detection (Water Bottle Travel vs School)
        mismatches = client.get("/api/v1/performance/mismatches")
        assert mismatches.status_code == 200
        clusters = [m["keyword_cluster"] for m in mismatches.json()]
        assert "School" in clusters

        # 7a2. AdFlight MCP JSON-RPC Server (/mcp)
        mcp_list = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert mcp_list.status_code == 200
        assert len(mcp_list.json()["result"]["tools"]) >= 6

        mcp_call = client.post(
            "/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {"name": "find_keyword_creative_mismatches", "arguments": {}},
            },
        )
        assert mcp_call.status_code == 200
        assert "School" in mcp_call.json()["result"]["content"][0]["text"]

        mcp_videos = client.post(
            "/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "list_scraped_video_mp4s", "arguments": {"only_playable_mp4": True}},
            },
        )
        assert mcp_videos.status_code == 200
        assert "productVideoOptimized.mp4" in mcp_videos.json()["result"]["content"][0]["text"]

        # 7b. Amazon Creative Guidelines & Pre-Moderation Compliance Gate
        guidelines = client.get("/api/v1/studio/amazon-guidelines")
        assert guidelines.status_code == 200
        assert "Sponsored Products Video" in guidelines.json()

        bad_check = client.post(
            "/api/v1/studio/compliance-check",
            json={
                "ad_type": "Sponsored Display",
                "headline": "BEST SELLER SALE ENDS TODAY!!",
                "contains_embedded_text_on_image": True,
            },
        )
        assert bad_check.status_code == 200
        assert bad_check.json()["passed"] is False
        assert len(bad_check.json()["errors"]) >= 3

        sp_video_check = client.post(
            "/api/v1/studio/compliance-check",
            json={
                "ad_type": "Sponsored Products Video",
                "headline": "Waterproof Recycled Shell Pour Test",
                "asin": "B0EVR1PACK",
                "feature_focus": "Waterproof Shell",
                "product_frame_coverage_pct": 62,
            },
        )
        assert sp_video_check.status_code == 200
        assert sp_video_check.json()["passed"] is True
        assert sp_video_check.json()["canonical_sp_video_filename"] == "ASIN_B0EVR1PACK_Waterproof-Shell.mp4"

        # 8. Split test telemetry sync & AI Strategist Q&A
        tests = client.get("/api/v1/split-tests").json()
        assert len(tests) >= 1
        split_id = tests[0]["id"]

        synced = client.post(f"/api/v1/split-tests/{split_id}/sync")
        assert synced.status_code == 200

        strat = client.post(
            "/api/v1/split-tests/strategist",
            json={
                "split_test_id": split_id,
                "question": "Why is Variant B winning on ROAS?",
            },
        )
        assert strat.status_code == 200
        assert len(strat.json()["creative_drivers"]) >= 2

        # 9. Talk to the Sponsored Ad (combining Ads Library + Asset Library -> Re-Engineer Brief)
        ad_chat = client.post(
            f"/api/v1/ads/{ad['id']}/chat",
            json={"question": "Which of our brand assets should we pair to beat this ad with a Sponsored Brand banner?"},
        )
        assert ad_chat.status_code == 200
        chat_data = ad_chat.json()
        assert len(chat_data["matched_assets"]) >= 1
        assert len(chat_data["reengineer_brief"]) > 20
        assert chat_data["recommended_format"] == "Sponsored Brand"

        # 10. SB v4 Campaign Structure Audit (v4 multi-ad ready vs legacy v3)
        sb_struct = client.get("/api/v1/split-tests/sb-structure")
        assert sb_struct.status_code == 200
        struct_data = sb_struct.json()
        assert any(c["api_version"] == "v4" and c["is_v4_split_test_ready"] for c in struct_data)
        assert any(c["api_version"] == "v3_legacy" and not c["is_v4_split_test_ready"] for c in struct_data)

        # 11. In-Test Split-Test Discussion Thread + 1-Click Upload Creative into SB v4 Test
        comments_before = client.get(f"/api/v1/split-tests/{split_id}/comments")
        assert comments_before.status_code == 200
        assert len(comments_before.json()) >= 2

        posted_comment = client.post(
            f"/api/v1/split-tests/{split_id}/comments",
            json={
                "author_name": "Maya Lin (Brand)",
                "author_role": "brand",
                "body": "Let's swap Variant A with our new challenger creative and run for 14 days.",
                "action_tag": "iterate",
            },
        )
        assert posted_comment.status_code == 200
        assert posted_comment.json()["action_tag"] == "iterate"

        uploaded_to_test = client.post(
            f"/api/v1/split-tests/{split_id}/upload-creative",
            json={
                "creative_id": creative_id,
                "target_slot": "variant_a",
                "ad_group_id": "adg_sb_v4_exact_01",
            },
        )
        assert uploaded_to_test.status_code == 200
        up_data = uploaded_to_test.json()
        assert up_data["split_test"]["variant_a"]["variant_id"] == creative_id
        assert up_data["moderation_status"] == "PENDING_REVIEW"

        # 12. Brand & Product Reverse-Engineering Playbook (Moodclue + Healthy Earth Snacks + MCP)
        playbook = client.post(
            "/api/v1/brands/reverse-engineer",
            json={
                "brand_name": "Moodclue",
                "product_name": "Gracie West Dish Cloth",
                "run_live_scrape": False,
            },
        )
        assert playbook.status_code == 200
        pb = playbook.json()
        assert len(pb["keyword_clusters"]) >= 4
        assert len(pb["winning_ads"]) >= 1
        assert pb["improvement_hypothesis"]["headline"]
        assert "format: videomd" in pb["master_video_md"]
        assert len(pb["master_shots"]) == 3
        assert len(pb["sp_video_plan"]) == 3

        mcp_pb = client.post(
            "/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "reverse_engineer_brand_product",
                    "arguments": {"brand_name": "Healthy Earth Snacks", "product_name": "Healthy Snacks Variety Pack"},
                },
            },
        )
        assert mcp_pb.status_code == 200
        assert "Nut Cravings" in mcp_pb.json()["result"]["content"][0]["text"]

        # 13. Project-Centric 6-Stage Workflow (Projects Hub -> Talk-Through -> Submit Hypothesis -> Approve -> Launch)
        projs = client.get("/api/v1/projects")
        assert projs.status_code == 200
        assert len(projs.json()) >= 3

        created_proj = client.post(
            "/api/v1/projects",
            json={
                "brand_name": "Nike",
                "product_name": "Running Shoes",
                "asin": "B0NIKE001",
                "goal": "Beat Top Running Shoes SB Video",
            },
        )
        assert created_proj.status_code == 200
        pid = created_proj.json()["project"]["id"]

        chatted = client.post(
            f"/api/v1/projects/{pid}/chat",
            json={"message": "Highlight carbon plate energy return and featherweight mesh breathability."},
        )
        assert chatted.status_code == 200
        assert len(chatted.json()["chat_history"]) >= 3

        submitted = client.post(
            f"/api/v1/projects/{pid}/submit-hypothesis",
            json={"ad_type": "Sponsored Brands Video", "num_variants": 2},
        )
        assert submitted.status_code == 200
        sub_data = submitted.json()
        assert sub_data["project"]["current_stage"] == 5
        assert len(sub_data["creatives"]) == 2

        # Approve first variant & launch project to Amazon Ads
        cid = sub_data["creatives"][0]["id"]
        app_resp = client.patch(
            f"/api/v1/studio/creatives/{cid}/status",
            json={"approval_status": "approved", "reviewer_name": "Brand Lead"},
        )
        assert app_resp.status_code == 200

        launched = client.post(f"/api/v1/projects/{pid}/launch")
        assert launched.status_code == 200
        assert launched.json()["launched_count"] == 1
        assert launched.json()["status"] == "launched"

        # 14. Compounding SQL Creative Vault & Good-vs-Bad Ad Labeling Model
        flywheel = client.get("/api/v1/ads/corpus-flywheel")
        assert flywheel.status_code == 200
        fw_data = flywheel.json()
        assert fw_data["total_creatives_stored"] >= 15
        assert len(fw_data["scale_projections"]) == 3
        assert len(fw_data["good_vs_bad_signals"]) == 4
        assert sub_data["creatives"][0]["video_url"] is not None

        # 15. Real OpenCV Frame-by-Frame Shot & Motion Forensics (JuneYaooo/rea-video engine)
        demo_mp4 = Path(__file__).resolve().parent.parent.parent / "frontend" / "public" / "demo" / "moodclue-sbv-12s.mp4"
        if demo_mp4.is_file():
            from app.services.rea_frame_forensics import decompose_video_file

            forensics = decompose_video_file(demo_mp4, brand_name="Moodclue", keyword="swedish dishcloth")
            assert forensics["engine"] == "rea-video-opencv-forensics-v1"
            assert forensics["shots_count"] >= 6
            assert forensics["cuts_per_minute"] > 20.0
            assert "[0-3s]" in forensics["gemini_omni_remake_prompt"]

    from app.database import engine

    engine.dispose()
    Path(_tmp.name).unlink(missing_ok=True)
