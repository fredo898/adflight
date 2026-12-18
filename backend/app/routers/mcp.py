"""AdFlight MCP (Model Context Protocol) JSON-RPC 2.0 endpoint.

Allows AI clients (Claude, ChatGPT, Cursor, Antigravity) to connect directly to
AdFlight via MCP and have interactive, data-backed conversations about:
  - Sponsored Ads keyword & creative performance (CTR, CVR, ROAS)
  - Keyword-to-creative mismatch diagnostics (e.g. Travel vs School water bottle)
  - Creative approval statuses & shareable review links
  - Generating targeted replacement creatives
  - Pushing approved creatives into Amazon Ads campaigns (white-labeled backend)
"""

from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import BrandAsset, CreativeVariant, DataDoePushLog, KeywordCreativePerformance, ScrapedAd
from app.routers.performance import compute_keyword_mismatches
from app.services.ad_analysis_service import analyze_scraped_ad
from app.services.ai_providers import generate_ad_creatives
from app.services.amazon_compliance import evaluate_creative_compliance
from app.services.brand_playbook_service import run_brand_reverse_engineering_playbook
from app.services.datadoe_service import push_creative_via_datadoe
from app.services.videomd_exporter import build_video_md_document

router = APIRouter(tags=["AdFlight MCP Server"])

MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "analyze_ad_creative",
        "description": (
            "Run Multimodal Video AI & Cross-Database Pattern Benchmarking on a Sponsored Brands Video or ad: "
            "detects visual elements, shot-level production origin (live/AI/3D/code), camera & lighting forensics, "
            "and recommends concrete frame-by-frame remake plans and a 3-slot SP Multi-Video plan."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "ad_id": {"type": "string", "description": "ID of the ad from the Ads Library"},
                "keyword": {"type": "string", "description": "Optional keyword to analyze the top ad for if ad_id is omitted"},
            },
        },
    },
    {
        "name": "reverse_engineer_brand_product",
        "description": (
            "End-to-end Brand + Product workflow: pass any brand & product (e.g. 'Nike' + 'Running Shoes' or "
            "'Moodclue' + 'Gracie West Dish Cloth'), expand buyer keywords, identify winning Amazon Sponsored Ads "
            "& Videos, and return a rea-video shot-by-shot remake playbook + layered VIDEO.md spec."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "brand_name": {"type": "string"},
                "product_name": {"type": "string"},
                "asin": {"type": "string"},
                "run_live_scrape": {"type": "boolean", "default": False},
            },
            "required": ["brand_name", "product_name"],
        },
    },
    {
        "name": "get_ad_video_md",
        "description": (
            "Return a layered, token-efficient VIDEO.md shot-by-shot reverse-engineering spec (L0 front-matter card, "
            "L1 overview, L2 videomd-timeline separating observed visuals from inferred made~ production methods, and "
            "L3 per-shot shooting plans / AI video prompts / Remotion specs) for any Amazon ad in the library."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "ad_id": {"type": "string", "description": "ID of the ad from the Ads Library"},
                "keyword": {"type": "string", "description": "Optional keyword if ad_id is omitted"},
            },
        },
    },
    {
        "name": "list_scraped_video_mp4s",
        "description": (
            "Return all SERP-extracted Amazon Sponsored Brands Video & Sponsored Products Video ads with their "
            "direct playable MP4 file URLs (video_url), ASINs, brands, placements, and keywords so LLMs can "
            "sync and analyze US SERP videos even without a US Amazon Ad Library."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "keyword": {"type": "string", "description": "Optional search keyword filter"},
                "brand": {"type": "string", "description": "Optional brand filter"},
                "only_playable_mp4": {
                    "type": "boolean",
                    "default": True,
                    "description": "When true, returns only videos with an extracted direct MP4 URL.",
                },
            },
        },
    },
    {
        "name": "get_keyword_ad_landscape",
        "description": (
            "Return all discovered Amazon Sponsored Brand, Sponsored Brands Video, and Sponsored Products ads "
            "grouped by search keyword, including brand names, ASINs, direct MP4 video URLs, prices, ratings, and quality scores."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "keyword": {"type": "string", "description": "Optional keyword filter"},
            },
        },
    },
    {
        "name": "get_sponsored_ads_performance",
        "description": (
            "Fetch Amazon Sponsored Ads performance broken down by product, campaign, keyword cluster, "
            "and active creative theme (impressions, clicks, CTR, conversions, CVR, ROAS)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "product_name": {"type": "string", "description": "Optional product filter, e.g. 'Water Bottle'"},
                "cluster": {"type": "string", "description": "Optional keyword cluster filter, e.g. 'Travel' or 'School'"},
            },
        },
    },
    {
        "name": "find_keyword_creative_mismatches",
        "description": (
            "Detect campaigns where a keyword cluster has significantly lower CTR/ROAS because the active creative "
            "doesn't match shopper intent (e.g. showing a Travel bottle creative on School keywords) and suggest replacement briefs."
        ),
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "list_creatives_and_approvals",
        "description": (
            "List creatives with their Approved / Not Approved / Pending status and shareable review link tokens "
            "for pasting into Monday.com, Notion, or Slack."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "approval_status": {"type": "string", "description": "Optional filter: pending | approved | not_approved | published"},
            },
        },
    },
    {
        "name": "set_creative_approval",
        "description": "Mark a creative as approved or not_approved (for example after a client confirms links in Monday or Notion).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "creative_id": {"type": "string"},
                "decision": {"type": "string", "enum": ["approved", "not_approved"]},
                "reviewer_note": {"type": "string"},
            },
            "required": ["creative_id", "decision"],
        },
    },
    {
        "name": "generate_creative_for_keywords",
        "description": "Generate Amazon-policy-compliant replacement creative variants tailored to a mismatched keyword cluster.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Creative brief tailored to target keywords"},
                "brand_name": {"type": "string"},
                "ad_type": {"type": "string", "default": "Sponsored Brand"},
                "num_variants": {"type": "integer", "default": 2},
            },
            "required": ["prompt", "brand_name"],
        },
    },
    {
        "name": "push_creative_to_amazon_campaign",
        "description": "Push an approved creative to a target Amazon Sponsored Ads campaign and ad group.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "creative_id": {"type": "string"},
                "campaign_id": {"type": "string"},
                "ad_group_id": {"type": "string"},
                "marketplace": {"type": "string", "default": "US"},
                "require_approval": {"type": "boolean", "default": True},
            },
            "required": ["creative_id", "campaign_id"],
        },
    },
]


class JsonRpcRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: str | int | None = None
    method: str
    params: dict[str, Any] | None = None


@router.get("/mcp/tools", summary="List AdFlight MCP tools for client discovery")
def list_mcp_tools_http() -> dict[str, Any]:
    return {
        "server": "adflight-mcp",
        "protocolVersion": "2025-03-26",
        "endpoint": "/mcp",
        "tools": MCP_TOOLS,
    }


async def _execute_tool(name: str, args: dict[str, Any], db: Session) -> dict[str, Any]:
    if name == "list_scraped_video_mp4s":
        query = db.query(ScrapedAd)
        if args.get("keyword"):
            query = query.filter(ScrapedAd.search_keyword.ilike(f"%{args['keyword']}%"))
        if args.get("brand"):
            query = query.filter(ScrapedAd.brand_name.ilike(f"%{args['brand']}%"))
        only_mp4 = args.get("only_playable_mp4", True)
        ads = query.all()
        videos = []
        for a in ads:
            is_video = "video" in a.ad_type.lower() or bool(a.video_url)
            if not is_video:
                continue
            if only_mp4 and not a.video_url:
                continue
            videos.append(
                {
                    "ad_id": a.id,
                    "asin": a.asin,
                    "brand_name": a.brand_name,
                    "ad_type": a.ad_type,
                    "search_keyword": a.search_keyword,
                    "marketplace": a.marketplace,
                    "placement": a.placement,
                    "headline": a.headline,
                    "video_mp4_url": a.video_url,
                    "thumbnail_url": a.image_url,
                    "landing_url": a.landing_url,
                    "rating": a.rating,
                    "review_count": a.review_count,
                    "price": a.price_display,
                    "duration_seconds": (a.raw_payload or {}).get("duration_seconds"),
                }
            )
        return {
            "total_videos": len(videos),
            "note": "Direct SERP-extracted Amazon MP4 URLs synced via AdFlight MCP (covers US where Amazon Ad Library does not exist).",
            "videos": videos,
        }

    if name == "get_keyword_ad_landscape":
        query = db.query(ScrapedAd)
        if args.get("keyword"):
            query = query.filter(ScrapedAd.search_keyword.ilike(f"%{args['keyword']}%"))
        ads = query.all()
        grouped: dict[str, list[dict[str, Any]]] = {}
        for a in ads:
            grouped.setdefault(a.search_keyword, []).append(
                {
                    "ad_id": a.id,
                    "asin": a.asin,
                    "brand_name": a.brand_name,
                    "ad_type": a.ad_type,
                    "headline": a.headline,
                    "placement": a.placement,
                    "video_mp4_url": a.video_url,
                    "image_url": a.image_url,
                    "landing_url": a.landing_url,
                    "price": a.price_display,
                    "rating": a.rating,
                    "review_count": a.review_count,
                    "quality_score": a.quality_score,
                }
            )
        return {"keywords_tracked": len(grouped), "landscape": grouped}

    if name == "analyze_ad_creative":
        ad = None
        if args.get("ad_id"):
            ad = db.query(ScrapedAd).filter(ScrapedAd.id == args["ad_id"]).first()
        elif args.get("keyword"):
            ad = (
                db.query(ScrapedAd)
                .filter(ScrapedAd.search_keyword.ilike(f"%{args['keyword']}%"))
                .first()
            )
        else:
            ad = db.query(ScrapedAd).first()
        if not ad:
            return {"error": "No matching ad found in Ads Library"}
        return analyze_scraped_ad(ad, db=db)

    if name == "reverse_engineer_brand_product":
        return await run_brand_reverse_engineering_playbook(
            db=db,
            brand_name=args["brand_name"],
            product_name=args["product_name"],
            asin=args.get("asin"),
            run_live_scrape=bool(args.get("run_live_scrape", False)),
        )

    if name == "get_ad_video_md":
        ad = None
        if args.get("ad_id"):
            ad = db.query(ScrapedAd).filter(ScrapedAd.id == args["ad_id"]).first()
        elif args.get("keyword"):
            ad = (
                db.query(ScrapedAd)
                .filter(ScrapedAd.search_keyword.ilike(f"%{args['keyword']}%"))
                .first()
            )
        else:
            ad = db.query(ScrapedAd).filter(ScrapedAd.video_url.isnot(None)).first() or db.query(ScrapedAd).first()
        if not ad:
            return {"error": "No matching ad found in Ads Library"}
        analysis = analyze_scraped_ad(ad, db=db)
        return build_video_md_document(ad, analysis)

    if name == "get_sponsored_ads_performance":
        query = db.query(KeywordCreativePerformance)
        if args.get("product_name"):
            query = query.filter(KeywordCreativePerformance.product_name.ilike(f"%{args['product_name']}%"))
        if args.get("cluster"):
            query = query.filter(KeywordCreativePerformance.keyword_cluster.ilike(f"%{args['cluster']}%"))
        rows = query.all()
        return {
            "count": len(rows),
            "keywords": [
                {
                    "product_name": r.product_name,
                    "asin": r.asin,
                    "campaign_id": r.campaign_id,
                    "campaign_name": r.campaign_name,
                    "keyword": r.keyword,
                    "keyword_cluster": r.keyword_cluster,
                    "active_creative_theme": r.active_creative_theme,
                    "ctr_pct": r.ctr,
                    "cvr_pct": r.cvr,
                    "roas": r.roas,
                    "impressions": r.impressions,
                    "clicks": r.clicks,
                    "conversions": r.conversions,
                }
                for r in rows
            ],
        }

    if name == "find_keyword_creative_mismatches":
        rows = db.query(KeywordCreativePerformance).all()
        opps = compute_keyword_mismatches(rows)
        return {"opportunities": [o.model_dump() for o in opps]}

    if name == "list_creatives_and_approvals":
        query = db.query(CreativeVariant)
        if args.get("approval_status"):
            query = query.filter(CreativeVariant.approval_status == args["approval_status"])
        items = query.all()
        return {
            "creatives": [
                {
                    "creative_id": c.id,
                    "brand_name": c.brand_name,
                    "ad_type": c.ad_type,
                    "variant_label": c.variant_label,
                    "headline": c.headline,
                    "approval_status": c.approval_status,
                    "review_path": f"/review/{c.share_token}",
                    "reviewer_note": c.reviewer_note,
                }
                for c in items
            ]
        }

    if name == "set_creative_approval":
        creative = db.query(CreativeVariant).filter(CreativeVariant.id == args["creative_id"]).first()
        if not creative:
            return {"error": f"Creative '{args['creative_id']}' not found"}
        creative.approval_status = args["decision"]
        if args.get("reviewer_note"):
            creative.reviewer_note = args["reviewer_note"]
        db.commit()
        return {
            "creative_id": creative.id,
            "approval_status": creative.approval_status,
            "review_path": f"/review/{creative.share_token}",
        }

    if name == "generate_creative_for_keywords":
        ad_type = args.get("ad_type", "Sponsored Brand")
        provider_used, variants = await generate_ad_creatives(
            prompt=args["prompt"],
            brand_name=args["brand_name"],
            ad_type=ad_type,
            num_variants=int(args.get("num_variants", 2)),
            assets=db.query(BrandAsset).limit(3).all(),
            reference_ads=db.query(ScrapedAd).limit(2).all(),
        )
        batch_id = f"batch_{uuid4().hex[:10]}"
        saved = []
        for item in variants:
            v = CreativeVariant(
                batch_id=batch_id,
                variant_label=item["variant_label"],
                ad_type=ad_type,
                brand_name=args["brand_name"],
                headline=item["headline"],
                body_copy=item["body_copy"],
                cta_text=item["cta_text"],
                prompt_used=args["prompt"],
                provider=provider_used,
                model_name=item["model_name"],
                image_url=item["image_url"],
                approval_status="pending",
            )
            db.add(v)
            db.flush()
            compliance = evaluate_creative_compliance(ad_type=ad_type, headline=v.headline, body_copy=v.body_copy)
            saved.append(
                {
                    "creative_id": v.id,
                    "headline": v.headline,
                    "body_copy": v.body_copy,
                    "approval_status": v.approval_status,
                    "review_path": f"/review/{v.share_token}",
                    "compliance_passed": compliance["passed"],
                }
            )
        db.commit()
        return {"batch_id": batch_id, "provider": provider_used, "variants": saved}

    if name == "push_creative_to_amazon_campaign":
        creative = db.query(CreativeVariant).filter(CreativeVariant.id == args["creative_id"]).first()
        if not creative:
            return {"error": f"Creative '{args['creative_id']}' not found"}
        if args.get("require_approval", True) and creative.approval_status not in {"approved", "published"}:
            return {
                "error": "Creative must be marked 'approved' before pushing to Amazon Ads.",
                "review_path": f"/review/{creative.share_token}",
            }
        is_mock, job_id, status, req_body, resp_body = await push_creative_via_datadoe(
            creative=creative,
            campaign_id=args["campaign_id"],
            ad_group_id=args.get("ad_group_id"),
            marketplace=args.get("marketplace", "US"),
        )
        creative.approval_status = "published"
        creative.datadoe_creative_id = resp_body.get("amazonCreativeId") or job_id
        log = DataDoePushLog(
            creative_id=creative.id,
            campaign_id=args["campaign_id"],
            ad_group_id=args.get("ad_group_id"),
            marketplace=args.get("marketplace", "US"),
            datadoe_job_id=job_id,
            status=status,
            is_mock=is_mock,
            request_payload=req_body,
            response_payload=resp_body,
        )
        db.add(log)
        db.commit()
        return {
            "job_id": job_id,
            "amazon_creative_id": creative.datadoe_creative_id,
            "campaign_id": args["campaign_id"],
            "status": status,
        }

    return {"error": f"Unknown tool '{name}'"}


@router.post("/mcp", summary="AdFlight MCP JSON-RPC 2.0 endpoint")
async def mcp_rpc(req: JsonRpcRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    if req.method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req.id,
            "result": {
                "protocolVersion": "2025-03-26",
                "serverInfo": {"name": "adflight-mcp", "version": "0.2.0"},
                "capabilities": {"tools": {}},
            },
        }
    if req.method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req.id,
            "result": {"tools": MCP_TOOLS},
        }
    if req.method == "tools/call":
        params = req.params or {}
        tool_name = params.get("name", "")
        arguments = params.get("arguments") or {}
        output = await _execute_tool(tool_name, arguments, db)
        return {
            "jsonrpc": "2.0",
            "id": req.id,
            "result": {
                "content": [{"type": "text", "text": json.dumps(output, indent=2)}],
                "isError": "error" in output,
            },
        }
    return {
        "jsonrpc": "2.0",
        "id": req.id,
        "error": {"code": -32601, "message": f"Method '{req.method}' not supported"},
    }
