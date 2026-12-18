"""FastAPI entrypoint with OpenAPI 3.1 metadata, CORS, uploads mount, and startup seeding."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import Base, SessionLocal, engine, get_db
from app.models import (
    BrandAsset,
    CreativeThread,
    CreativeVariant,
    DataDoePushLog,
    ScrapedAd,
    SplitTest,
    WorkspaceState,
)
from app.routers import ads, assets, datadoe, discussions, split_tests, studio
from app.schemas import WorkspaceOverview
from app.seed import seed_database

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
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
    summary="Open-source Amazon Sponsored Ads creative research, generation, review & DataDoe publishing API.",
    description=(
        "AdFlight ingests and cleans Amazon Sponsored Ads via Apify, organizes brand/agency creative assets, "
        "generates policy-aware ad variants via pluggable AI models (Gemini, OpenAI, Mock), enables "
        "in-depth Brand & Agency creative review threads with pinned annotations, and publishes approved "
        "creatives to Amazon Ads through the DataDoe connector."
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

app.include_router(ads.router)
app.include_router(assets.router)
app.include_router(studio.router)
app.include_router(discussions.router)
app.include_router(split_tests.router)
app.include_router(datadoe.router)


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
        datadoe_mode=settings.datadoe_mode,
        apify_configured=bool(settings.apify_api_token),
        counts={
            "ads": db.query(ScrapedAd).count(),
            "assets": db.query(BrandAsset).count(),
            "creatives": db.query(CreativeVariant).count(),
            "discussions": db.query(CreativeThread).count(),
            "split_tests": db.query(SplitTest).count(),
            "datadoe_pushes": db.query(DataDoePushLog).count(),
        },
    )
