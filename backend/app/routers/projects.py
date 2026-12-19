"""Project-Centric 6-Stage Campaign Workflow routes.

Every Brand + Product gets its own clean, self-contained Project carrying a
concrete goal from Stage 1 (Goal & Talk-Through) -> Stage 2 (Competitor Intel)
-> Stage 3 (Asset Check) -> Stage 4 (Video Hypothesis) -> Stage 5 (Submit &
Approve) -> Stage 6 (Ready to Launch).
"""

from __future__ import annotations

import re
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    BrandAsset,
    CampaignProject,
    CreativeVariant,
    DataDoePushLog,
    ScrapedAd,
)
from app.schemas import (
    AssetGapItem,
    BrandAssetOut,
    BrandPlaybookOut,
    CampaignProjectCreate,
    CampaignProjectDetail,
    CampaignProjectSummary,
    CreativeVariantOut,
    ProjectChatRequest,
    ProjectChatTurn,
    ProjectLaunchReadiness,
    ProjectLaunchResponse,
    ProjectStageUpdate,
    ProjectSubmitHypothesisRequest,
    ScrapedAdOut,
)
from app.services.ai_providers import generate_ad_creatives
from app.services.amazon_compliance import evaluate_creative_compliance
from app.services.apify_service import run_apify_scrape
from app.services.brand_playbook_service import (
    expand_product_keywords,
    run_brand_reverse_engineering_playbook,
)
from app.services.datadoe_service import push_creative_via_datadoe

router = APIRouter(prefix="/api/v1/projects", tags=["Projects (6-Stage Workflow)"])

STAGE_STATUS_MAP = {
    1: "setup",
    2: "intel",
    3: "assets",
    4: "hypothesis",
    5: "approval",
    6: "ready_to_launch",
}


def _scope_project_ads(db: Session, project: CampaignProject) -> list[ScrapedAd]:
    """Return ONLY the scraped ads matching this project's keywords or brand."""
    all_ads = db.query(ScrapedAd).order_by(desc(ScrapedAd.created_at)).all()
    kws = [str(k).lower().strip() for k in (project.keywords or []) if str(k).strip()]
    tokens = {
        tok
        for kw in kws
        for tok in re.findall(r"[a-z0-9]+", kw)
        if len(tok) > 2 and tok not in {"for", "and", "the", "best", "set", "with", "pack"}
    }
    matched: list[ScrapedAd] = []
    for ad in all_ads:
        ad_kw = (ad.search_keyword or "").lower()
        hay = f"{ad_kw} {ad.brand_name or ''} {ad.headline or ''}".lower()
        if any(k in ad_kw or ad_kw in k for k in kws):
            matched.append(ad)
        elif project.brand_name.lower() in hay:
            matched.append(ad)
        elif tokens and sum(1 for t in tokens if t in hay) >= 2:
            matched.append(ad)
    # Sort playable MP4 SB Videos first
    matched.sort(key=lambda a: (1 if a.video_url else 0, a.quality_score or 0), reverse=True)
    return matched


def _scope_project_assets(db: Session, project: CampaignProject) -> list[BrandAsset]:
    """Return assets linked explicitly to this project (or matching brand name)."""
    all_assets = db.query(BrandAsset).order_by(desc(BrandAsset.created_at)).all()
    explicit = set(project.asset_ids or [])
    matched = [
        a
        for a in all_assets
        if a.id in explicit or project.brand_name.lower() in (a.brand_name or "").lower()
    ]
    return matched


def _scope_project_creatives(db: Session, project: CampaignProject) -> list[CreativeVariant]:
    """Return creatives generated for this project."""
    all_creatives = db.query(CreativeVariant).order_by(desc(CreativeVariant.created_at)).all()
    explicit = set(project.creative_ids or [])
    return [
        c
        for c in all_creatives
        if c.id in explicit or project.brand_name.lower() in (c.brand_name or "").lower()
    ]


def _serialize_summary(db: Session, project: CampaignProject) -> CampaignProjectSummary:
    ads = _scope_project_ads(db, project)
    assets = _scope_project_assets(db, project)
    creatives = _scope_project_creatives(db, project)
    approved = [c for c in creatives if c.approval_status in {"approved", "published"}]
    videos = [a for a in ads if a.video_url or "video" in (a.ad_type or "").lower()]
    return CampaignProjectSummary(
        id=project.id,
        name=project.name,
        brand_name=project.brand_name,
        product_name=project.product_name,
        asin=project.asin,
        marketplace=project.marketplace,
        goal=project.goal,
        target_formats=list(project.target_formats or []),
        keywords=list(project.keywords or []),
        current_stage=project.current_stage,
        status=project.status,
        competitor_count=len(ads),
        video_count=len(videos),
        asset_count=len(assets),
        creative_count=len(creatives),
        approved_count=len(approved),
        campaign_id=project.campaign_id,
        ad_group_id=project.ad_group_id,
        updated_at=project.updated_at,
    )


def _compute_asset_gaps(project: CampaignProject, assets: list[BrandAsset]) -> list[AssetGapItem]:
    """Audit this project's uploaded assets against required winning video/banner shots."""
    has_product_photo = any(a.asset_type.lower() == "product photo" for a in assets)
    has_lifestyle = any(a.asset_type.lower() == "lifestyle" for a in assets)
    has_video = any(a.asset_type.lower() == "video" for a in assets)

    return [
        AssetGapItem(
            shot_phase="Shot 1 · 0–3s Physical Proof Hook (Raw Clip or Product Hero)",
            status="matched" if has_video else "missing_gap",
            detail=(
                "Raw brand video B-roll detected — ready to cut a 0–3s muted-autoplay hook."
                if has_video
                else f"No raw video clip uploaded yet for {project.brand_name} {project.product_name}."
            ),
            recommended_action=(
                "Use existing video asset for Shot 1 live hook."
                if has_video
                else "Upload a 6–15s raw hands-on demo clip OR let our AI Video model generate Shot 1 from your product photo."
            ),
        ),
        AssetGapItem(
            shot_phase="Shot 2 · >=50% Product Hero Framing (Pack / Macro Photo)",
            status="matched" if has_product_photo else "missing_gap",
            detail=(
                "High-res product photography available for macro close-up & image-to-video generation."
                if has_product_photo
                else f"Missing crisp product hero photo for {project.product_name}."
            ),
            recommended_action=(
                "Pair matched product photo into Sponsored Brand & SP Video slots."
                if has_product_photo
                else "Upload 1 clean studio/product photo (>=1200px) so AI keeps exact packaging & silhouette."
            ),
        ),
        AssetGapItem(
            shot_phase="Shot 3 · Lifestyle Context (1200×628 Sponsored Brand Banner)",
            status="matched" if has_lifestyle else "missing_gap",
            detail=(
                "Lifestyle imagery ready for Sponsored Brands v4 custom image split testing."
                if has_lifestyle
                else "No lifestyle scene uploaded yet for Sponsored Brands custom banner."
            ),
            recommended_action=(
                "Ready for SB v4 banner split-testing (zero embedded text)."
                if has_lifestyle
                else "Upload a lifestyle photo OR generate clean 1200×628 lifestyle variants in Stage 4."
            ),
        ),
    ]


async def _serialize_detail(db: Session, project: CampaignProject) -> CampaignProjectDetail:
    summary = _serialize_summary(db, project)
    competitor_ads = _scope_project_ads(db, project)
    matched_assets = _scope_project_assets(db, project)
    creatives = _scope_project_creatives(db, project)
    asset_gaps = _compute_asset_gaps(project, matched_assets)

    playbook_dict = await run_brand_reverse_engineering_playbook(
        db=db,
        brand_name=project.brand_name,
        product_name=project.product_name,
        asin=project.asin,
        extra_keywords=list(project.keywords or []),
        marketplace=project.marketplace,
        run_live_scrape=False,
    )

    approved = [c for c in creatives if c.approval_status in {"approved", "published"}]
    pending = [c for c in creatives if c.approval_status == "pending"]
    compliance_ok = all(
        evaluate_creative_compliance(ad_type=c.ad_type, headline=c.headline, body_copy=c.body_copy)["passed"]
        for c in approved
    ) if approved else False

    ready = len(approved) > 0 and compliance_ok
    checklist = [
        f"{'✓' if len(competitor_ads) > 0 else '○'} Competitor Intel: {len(competitor_ads)} project-scoped Amazon ads analyzed",
        f"{'✓' if len(matched_assets) > 0 else '○'} Brand Assets: {len(matched_assets)} files matched ({sum(1 for g in asset_gaps if g.status == 'missing_gap')} gaps flagged)",
        f"{'✓' if len(creatives) > 0 else '○'} Hypothesis Produced: {len(creatives)} creative variants generated",
        f"{'✓' if len(approved) > 0 else '○'} Client Approval Gate: {len(approved)} Approved · {len(pending)} Pending",
        f"{'✓' if compliance_ok else '○'} Amazon Policy & SB v4 Ad Group Preflight ({project.ad_group_id})",
    ]

    chat_turns = [
        ProjectChatTurn(role=m.get("role", "advisor"), text=m.get("text", ""))
        for m in (project.chat_history or [])
    ]

    return CampaignProjectDetail(
        project=summary,
        brief_notes=project.brief_notes or "",
        chat_history=chat_turns,
        competitor_ads=[ScrapedAdOut.model_validate(a) for a in competitor_ads],
        matched_assets=[BrandAssetOut.model_validate(a) for a in matched_assets],
        asset_gaps=asset_gaps,
        playbook=BrandPlaybookOut(**playbook_dict),
        creatives=[CreativeVariantOut.model_validate(c) for c in creatives],
        launch_readiness=ProjectLaunchReadiness(
            ready_to_launch=ready,
            approved_creatives_count=len(approved),
            pending_creatives_count=len(pending),
            compliance_all_passed=compliance_ok,
            target_campaign_id=project.campaign_id,
            target_ad_group_id=project.ad_group_id,
            checklist=checklist,
        ),
    )


@router.get("", response_model=list[CampaignProjectSummary], summary="List all Brand + Product projects")
def list_projects(db: Session = Depends(get_db)) -> list[CampaignProjectSummary]:
    projects = db.query(CampaignProject).order_by(desc(CampaignProject.updated_at)).all()
    return [_serialize_summary(db, p) for p in projects]


@router.post("", response_model=CampaignProjectDetail, summary="Create a new goal-driven Brand + Product project")
async def create_project(
    payload: CampaignProjectCreate,
    db: Session = Depends(get_db),
) -> CampaignProjectDetail:
    clusters = expand_product_keywords(payload.brand_name, payload.product_name, payload.extra_keywords)
    keywords = [c["keyword"] for c in clusters]
    slug = re.sub(r"[^a-z0-9]+", "_", payload.brand_name.lower()).strip("_")[:18] or "brand"

    initial_chat = [
        {
            "role": "advisor",
            "text": (
                f"Project initialized for **{payload.brand_name} — {payload.product_name}** with goal: **{payload.goal}**. "
                f"I expanded {len(keywords)} target Amazon keywords ({', '.join(keywords[:3])}). "
                "Tell me your #1 product differentiator or buyer objection to lock the brief, or advance straight to Stage 2 (Competitor Intel)."
            ),
        }
    ]

    project = CampaignProject(
        name=f"{payload.brand_name} — {payload.product_name}",
        brand_name=payload.brand_name.strip(),
        product_name=payload.product_name.strip(),
        asin=(payload.asin or "").strip() or None,
        marketplace=payload.marketplace,
        goal=payload.goal.strip(),
        keywords=keywords,
        brief_notes=payload.brief_notes.strip(),
        chat_history=initial_chat,
        current_stage=1,
        status="setup",
        campaign_id=f"cmp_sbv4_{slug}_{uuid4().hex[:4]}",
        ad_group_id=f"adg_sb_v4_{slug}_exact",
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return await _serialize_detail(db, project)


@router.get("/{project_id}", response_model=CampaignProjectDetail, summary="Get complete 6-stage workspace for a project")
async def get_project(project_id: str, db: Session = Depends(get_db)) -> CampaignProjectDetail:
    project = db.query(CampaignProject).filter(CampaignProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return await _serialize_detail(db, project)


@router.post(
    "/{project_id}/chat",
    response_model=CampaignProjectDetail,
    summary="Stage 1 Talk-Through: discuss Brand, Product, Goal & objections to lock the project brief",
)
async def chat_project_brief(
    project_id: str,
    payload: ProjectChatRequest,
    db: Session = Depends(get_db),
) -> CampaignProjectDetail:
    project = db.query(CampaignProject).filter(CampaignProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    history = list(project.chat_history or [])
    history.append({"role": "user", "text": payload.message.strip()})

    notes = (project.brief_notes or "").strip()
    updated_notes = f"{notes}\n- {payload.message.strip()}".strip() if notes else payload.message.strip()

    ads = _scope_project_ads(db, project)
    videos = [a for a in ads if a.video_url or "video" in (a.ad_type or "").lower()]
    advisor_reply = (
        f"Got it — locked that angle into **{project.name}**'s brief. "
        f"I found **{len(ads)} project-scoped Amazon ads ({len(videos)} videos)** across your target keywords ({', '.join((project.keywords or [])[:3])}). "
        "Next step: move to **Stage 2 (Competitor Intel)** to inspect their winning hooks & `VIDEO.md` teardowns, then verify your brand files in **Stage 3 (Asset Check)**."
    )
    history.append({"role": "advisor", "text": advisor_reply})

    project.chat_history = history
    project.brief_notes = updated_notes
    db.commit()
    db.refresh(project)
    return await _serialize_detail(db, project)


@router.patch(
    "/{project_id}/stage",
    response_model=CampaignProjectDetail,
    summary="Update project stage (1..6), goal, keywords, or linked brand assets",
)
async def update_project_stage(
    project_id: str,
    payload: ProjectStageUpdate,
    db: Session = Depends(get_db),
) -> CampaignProjectDetail:
    project = db.query(CampaignProject).filter(CampaignProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if payload.current_stage is not None:
        project.current_stage = payload.current_stage
        project.status = STAGE_STATUS_MAP.get(payload.current_stage, project.status)
    if payload.goal is not None:
        project.goal = payload.goal
    if payload.keywords is not None:
        project.keywords = [k.strip() for k in payload.keywords if k.strip()]
    if payload.asset_ids is not None:
        project.asset_ids = payload.asset_ids
    if payload.brief_notes is not None:
        project.brief_notes = payload.brief_notes
    db.commit()
    db.refresh(project)
    return await _serialize_detail(db, project)


@router.post(
    "/{project_id}/scan-competitors",
    response_model=CampaignProjectDetail,
    summary="Stage 2: Run live Amazon SERP discovery for this project's primary keyword",
)
async def scan_project_competitors(
    project_id: str,
    db: Session = Depends(get_db),
) -> CampaignProjectDetail:
    project = db.query(CampaignProject).filter(CampaignProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    project_kws = [k for k in (project.keywords or []) if k.strip()][:3]
    primary_kw = project_kws[0] if project_kws else project.product_name
    await run_apify_scrape(
        db=db,
        search_keyword=primary_kw,
        search_keywords=project_kws or [primary_kw],
        marketplace=project.marketplace,
        max_items=30,
        max_pages=2,
        use_live_apify=True,
    )
    if project.current_stage < 2:
        project.current_stage = 2
        project.status = "intel"
    db.commit()
    db.refresh(project)
    return await _serialize_detail(db, project)


@router.post(
    "/{project_id}/submit-hypothesis",
    response_model=CampaignProjectDetail,
    summary="Stage 4 -> 5: Submit the reverse-engineered video hypothesis, produce variants & route to Approval Gate",
)
async def submit_project_hypothesis(
    project_id: str,
    payload: ProjectSubmitHypothesisRequest,
    db: Session = Depends(get_db),
) -> CampaignProjectDetail:
    project = db.query(CampaignProject).filter(CampaignProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    detail_before = await _serialize_detail(db, project)
    pb = detail_before.playbook
    if payload.ad_type == "Sponsored Products Video":
        brief = pb.sp_video_brief
    elif payload.ad_type == "Sponsored Brand":
        brief = pb.sb_banner_brief
    else:
        brief = pb.sb_video_brief

    if project.brief_notes:
        brief = f"{brief} Brand kickoff notes: {project.brief_notes}"

    ref_ads = _scope_project_ads(db, project)[:2]
    assets = _scope_project_assets(db, project)[:3]
    provider_used, variants = await generate_ad_creatives(
        prompt=brief,
        brand_name=project.brand_name,
        ad_type=payload.ad_type,
        num_variants=payload.num_variants,
        assets=assets,
        reference_ads=ref_ads,
    )

    batch_id = f"proj_{project.id[:6]}_{uuid4().hex[:6]}"
    new_ids = list(project.creative_ids or [])
    for item in variants:
        v = CreativeVariant(
            batch_id=batch_id,
            variant_label=item["variant_label"],
            ad_type=payload.ad_type,
            brand_name=project.brand_name,
            headline=item["headline"],
            body_copy=item["body_copy"],
            cta_text=item["cta_text"],
            prompt_used=brief,
            provider=provider_used,
            model_name=item["model_name"],
            image_url=item["image_url"],
            video_url=item.get("video_url"),
            reference_ad_ids=[a.id for a in ref_ads],
            asset_ids=[a.id for a in assets],
            approval_status="pending",
        )
        db.add(v)
        db.flush()
        new_ids.append(v.id)

    project.creative_ids = new_ids
    project.current_stage = 5
    project.status = "approval"
    db.commit()
    db.refresh(project)
    return await _serialize_detail(db, project)


@router.post(
    "/{project_id}/launch",
    response_model=ProjectLaunchResponse,
    summary="Stage 6: Push all Approved creatives in this project straight to Amazon Ads",
)
async def launch_project_to_amazon(
    project_id: str,
    db: Session = Depends(get_db),
) -> ProjectLaunchResponse:
    project = db.query(CampaignProject).filter(CampaignProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    creatives = _scope_project_creatives(db, project)
    approved = [c for c in creatives if c.approval_status in {"approved", "published"}]
    if not approved:
        raise HTTPException(
            status_code=409,
            detail="No approved creatives in this project yet. Approve at least one creative in Stage 5 before launching.",
        )

    job_ids: list[str] = []
    for creative in approved:
        is_mock, job_id, status, req_payload, resp_payload = await push_creative_via_datadoe(
            creative=creative,
            campaign_id=project.campaign_id,
            ad_group_id=project.ad_group_id,
            marketplace=project.marketplace,
        )
        creative.approval_status = "published"
        creative.datadoe_creative_id = resp_payload.get("amazonCreativeId") or job_id
        db.add(
            DataDoePushLog(
                creative_id=creative.id,
                campaign_id=project.campaign_id,
                ad_group_id=project.ad_group_id,
                marketplace=project.marketplace,
                datadoe_job_id=job_id,
                status=status,
                is_mock=is_mock,
                request_payload=req_payload,
                response_payload=resp_payload,
            )
        )
        job_ids.append(job_id)

    project.current_stage = 6
    project.status = "launched"
    db.commit()

    return ProjectLaunchResponse(
        project_id=project.id,
        launched_count=len(job_ids),
        campaign_id=project.campaign_id,
        ad_group_id=project.ad_group_id,
        push_job_ids=job_ids,
        status="launched",
        message=f"Launched {len(job_ids)} approved creative(s) for {project.name} into Amazon Ads ({project.campaign_id}).",
    )
