"""Amazon Ads Publishing & Connection routes (internally bridged via backend connector)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import CreativeVariant, DataDoePushLog
from app.schemas import (
    AmazonConnectionStatusOut,
    AmazonPublishRequest,
    AmazonPushLogOut,
)
from app.services.datadoe_service import DELEGATED_AMAZON_SCOPES, push_creative_via_datadoe

router = APIRouter(prefix="/api/v1/amazon", tags=["Amazon Ads Publishing"])


@router.get(
    "/status",
    response_model=AmazonConnectionStatusOut,
    summary="Inspect Amazon Ads account connection status and capabilities",
)
def amazon_connection_status(db: Session = Depends(get_db)) -> AmazonConnectionStatusOut:
    settings = get_settings()
    clean_scopes = [s.split(" (")[0] for s in DELEGATED_AMAZON_SCOPES]
    return AmazonConnectionStatusOut(
        mode="sandbox" if settings.datadoe_mode == "mock" else "live",
        connected=bool(settings.datadoe_api_key and settings.datadoe_account_id),
        account_id=settings.datadoe_account_id or "amzn_acct_everleaf_demo",
        capabilities=clean_scopes,
        total_pushes=db.query(DataDoePushLog).count(),
    )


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
