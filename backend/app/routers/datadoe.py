"""Amazon Ads 1-Button Onboarding & Publishing routes (DataDoe branded token + Direct LwA adapter)."""

from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import AmazonAccountConnection, CreativeVariant, DataDoePushLog
from app.schemas import (
    AmazonAccountConnectionOut,
    AmazonConnectCompleteRequest,
    AmazonConnectStartRequest,
    AmazonConnectStartResponse,
    AmazonConnectionStatusOut,
    AmazonPublishRequest,
    AmazonPushLogOut,
)
from app.services.datadoe_service import (
    DELEGATED_AMAZON_SCOPES,
    build_one_click_connect_session,
    default_connection_expiry,
    push_creative_via_datadoe,
)

router = APIRouter(prefix="/api/v1/amazon", tags=["Amazon Ads Onboarding & Publishing"])


@router.get(
    "/status",
    response_model=AmazonConnectionStatusOut,
    summary="Inspect Amazon Ads account connection status, provider mode, and capabilities",
)
def amazon_connection_status(db: Session = Depends(get_db)) -> AmazonConnectionStatusOut:
    settings = get_settings()
    clean_scopes = [s.split(" (")[0] for s in DELEGATED_AMAZON_SCOPES]
    accounts_count = (
        db.query(AmazonAccountConnection)
        .filter(AmazonAccountConnection.status == "connected")
        .count()
    )
    latest_account = (
        db.query(AmazonAccountConnection)
        .filter(AmazonAccountConnection.status == "connected")
        .order_by(desc(AmazonAccountConnection.connected_at))
        .first()
    )
    return AmazonConnectionStatusOut(
        mode="sandbox" if settings.datadoe_mode == "mock" else "live",
        provider=settings.amazon_ads_provider,
        connected=bool(accounts_count > 0 or (settings.datadoe_api_key and settings.datadoe_account_id)),
        account_id=(
            latest_account.account_id
            if latest_account
            else (settings.datadoe_account_id or "amzn_acct_everleaf_demo")
        ),
        capabilities=clean_scopes,
        total_pushes=db.query(DataDoePushLog).count(),
        connected_accounts_count=accounts_count,
        supports_one_click_connect=True,
    )


@router.get(
    "/accounts",
    response_model=list[AmazonAccountConnectionOut],
    summary="List connected seller & agency Amazon Ads accounts",
)
def list_connected_accounts(db: Session = Depends(get_db)) -> list[AmazonAccountConnection]:
    return (
        db.query(AmazonAccountConnection)
        .order_by(desc(AmazonAccountConnection.connected_at))
        .all()
    )


@router.post(
    "/connect/start",
    response_model=AmazonConnectStartResponse,
    summary="Start 1-button Amazon Ads onboarding (DataDoe branded approval token or Direct LwA OAuth)",
)
def start_one_click_connect(
    payload: AmazonConnectStartRequest,
) -> AmazonConnectStartResponse:
    session = build_one_click_connect_session(
        brand_name=payload.brand_name,
        region=payload.region,
        marketplace=payload.marketplace,
        provider_override=payload.provider,
    )
    return AmazonConnectStartResponse(**session)


@router.post(
    "/connect/complete",
    response_model=AmazonAccountConnectionOut,
    summary="Complete 1-button onboarding callback and store connected Amazon Ads profile",
)
def complete_one_click_connect(
    payload: AmazonConnectCompleteRequest,
    db: Session = Depends(get_db),
) -> AmazonAccountConnection:
    settings = get_settings()
    provider = payload.provider or settings.amazon_ads_provider
    slug = "".join(ch for ch in payload.brand_name.lower() if ch.isalnum())[:12] or "brand"
    account_id = payload.account_id or f"dd_acct_{slug}_{uuid4().hex[:6]}"
    profile_id = payload.profile_id or str(100000000 + int(uuid4().hex[:7], 16) % 899999999)
    brand_entity_id = payload.brand_entity_id or f"ENTITY{uuid4().hex[:10].upper()}"

    conn = AmazonAccountConnection(
        provider=provider,
        brand_name=payload.brand_name,
        account_id=account_id,
        profile_id=profile_id,
        brand_entity_id=brand_entity_id,
        region=payload.region,
        marketplace=payload.marketplace,
        approval_token=payload.approval_token,
        scopes=["advertising::campaign_management"],
        status="connected",
        expires_at=default_connection_expiry(),
    )
    db.add(conn)
    db.commit()
    db.refresh(conn)
    return conn


@router.delete(
    "/accounts/{connection_id}",
    summary="Disconnect an onboarded Amazon Ads account",
)
def disconnect_amazon_account(
    connection_id: str,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    conn = (
        db.query(AmazonAccountConnection)
        .filter(AmazonAccountConnection.id == connection_id)
        .first()
    )
    if not conn:
        raise HTTPException(status_code=404, detail="Connected Amazon account not found")
    db.delete(conn)
    db.commit()
    return {"status": "disconnected", "id": connection_id}


@router.get("/logs", response_model=list[AmazonPushLogOut], summary="List creative upload pushes to Amazon Ads")
def list_push_logs(db: Session = Depends(get_db)) -> list[DataDoePushLog]:
    return db.query(DataDoePushLog).order_by(desc(DataDoePushLog.created_at)).limit(50).all()


@router.post(
    "/publish",
    response_model=AmazonPushLogOut,
    summary="Push an approved creative package to Amazon Ads",
)
async def publish_to_amazon(
    payload: AmazonPublishRequest,
    db: Session = Depends(get_db),
) -> DataDoePushLog:
    creative = db.query(CreativeVariant).filter(CreativeVariant.id == payload.creative_id).first()
    if not creative:
        raise HTTPException(status_code=404, detail="Creative not found")

    if payload.require_approval and creative.approval_status not in {"approved", "published"}:
        raise HTTPException(
            status_code=409,
            detail="Creative must be marked 'Approved' before pushing to Amazon Ads.",
        )

    is_mock, job_id, status, req_body, resp_body = await push_creative_via_datadoe(
        creative=creative,
        campaign_id=payload.campaign_id,
        ad_group_id=payload.ad_group_id,
        marketplace=payload.marketplace,
    )

    creative.approval_status = "published"
    creative.datadoe_creative_id = resp_body.get("amazonCreativeId") or job_id

    log = DataDoePushLog(
        creative_id=creative.id,
        campaign_id=payload.campaign_id,
        ad_group_id=payload.ad_group_id,
        marketplace=payload.marketplace,
        datadoe_job_id=job_id,
        status=status,
        is_mock=is_mock,
        request_payload=req_body,
        response_payload=resp_body,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log
