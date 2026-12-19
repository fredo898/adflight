"""FastAPI entrypoint with OpenAPI 3.1 metadata, CORS, uploads mount, and startup seeding."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import Base, SessionLocal, engine, get_db
from app.models import (
    AmazonAccountConnection,
    BrandAsset,
    CampaignProject,
    CreativeThread,
    CreativeVariant,
    DataDoePushLog,
    KeywordCreativePerformance,
    ScrapedAd,
    SplitTest,
    UsageLedgerEntry,
    WorkspaceState,
)
from app.routers import ads, assets, billing, brands, datadoe, discussions, mcp, performance, projects, reviews, split_tests, studio
from app.schemas import WorkspaceOverview
from app.seed import seed_database

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    # Safe idempotent column migrations for pre-existing SQLite or PostgreSQL tables
    migration_stmts = [
        "ALTER TABLE workspace_state ADD COLUMN base_plan_monthly_usd FLOAT DEFAULT 1.0",
        "ALTER TABLE scraped_ads ADD COLUMN sighting_count INTEGER DEFAULT 1",
        "ALTER TABLE scraped_ads ADD COLUMN learned_hook_pattern VARCHAR(80) DEFAULT '0-3s Visual Proof Hook'",
        "ALTER TABLE scraped_ads ADD COLUMN last_seen_at TIMESTAMP",
        "ALTER TABLE creative_variants ADD COLUMN video_url VARCHAR(600)",
    ]
    for stmt in migration_stmts:
        try:
            with engine.begin() as conn:
                conn.execute(text(stmt))
        except Exception:
            pass
    uploads_dir = Path(settings.uploads_dir)
    uploads_dir.mkdir(parents=True, exist_ok=True)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    summary="Open-source Amazon Sponsored Ads creative intelligence, review, MCP & publishing API.",
    description=(
        "AdFlight pulls and cleans Amazon Sponsored Ads search intelligence, organizes brand/agency creative assets, "
        "generates policy-compliant ad variants, streamlines Approve/Not Approved reviews with shareable links for "
        "Monday.com & Notion, exposes keyword-to-creative mismatch insights via MCP (/mcp), and pushes approved "
        "creatives directly to Amazon Ads."
    ),
    license_info={"name": "MIT", "url": "https://opensource.org/licenses/MIT"},
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

uploads_path = Path(settings.uploads_dir)
uploads_path.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_path)), name="uploads")

app.include_router(projects.router)
app.include_router(ads.router)
app.include_router(brands.router)
app.include_router(assets.router)
app.include_router(studio.router)
app.include_router(discussions.router)
app.include_router(reviews.router)
app.include_router(performance.router)
app.include_router(split_tests.router)
app.include_router(datadoe.router)
app.include_router(billing.router)
app.include_router(mcp.router)


@app.get("/health", tags=["System"], summary="Health check")
def health() -> dict[str, str]:
    return {"status": "ok", "version": settings.app_version}


@app.get(
    "/api/v1/workspace",
    response_model=WorkspaceOverview,
    tags=["System"],
    summary="Get workspace overview, credit balance, and module counts",
)
def workspace_overview(db: Session = Depends(get_db)) -> WorkspaceOverview:
    state = db.query(WorkspaceState).first()
    return WorkspaceOverview(
        workspace_name=state.workspace_name if state else "Everleaf Studio",
        ai_credits=state.ai_credits if state else 2450,
        plan_name=state.plan_name if state else "Agency Growth",
        active_ai_provider=settings.ai_default_provider,
        amazon_connection_mode="sandbox" if settings.datadoe_mode == "mock" else "live",
        apify_configured=bool(settings.apify_api_token),
        mcp_endpoint="/mcp",
        counts={
            "projects": db.query(CampaignProject).count(),
            "ads": db.query(ScrapedAd).count(),
            "assets": db.query(BrandAsset).count(),
            "creatives": db.query(CreativeVariant).count(),
            "discussions": db.query(CreativeThread).count(),
            "split_tests": db.query(SplitTest).count(),
            "amazon_pushes": db.query(DataDoePushLog).count(),
            "keywords": db.query(KeywordCreativePerformance).count(),
            "connected_accounts": db.query(AmazonAccountConnection).count(),
        },
    )
