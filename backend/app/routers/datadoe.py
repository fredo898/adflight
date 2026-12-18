"""DataDoe Connector routes for publishing approved creatives to Amazon Ads."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import CreativeVariant, DataDoePushLog
from app.schemas import DataDoePublishRequest, DataDoePushLogOut, DataDoeStatusOut
from app.services.datadoe_service import DELEGATED_AMAZON_SCOPES, push_creative_via_datadoe

router = APIRouter(prefix="/api/v1/datadoe", tags=["DataDoe Amazon Connector"])


@router.get("/status", response_model=DataDoeStatusOut, summary="Inspect DataDoe connector status & scopes")
def datadoe_status(db: Session = Depends(get_db)) -> DataDoeStatusOut:
    settings = get_settings()
    return DataDoeStatusOut(
        mode=settings.datadoe_mode,
        api_url=settings.datadoe_api_url,
        configured=bool(settings.datadoe_api_key and settings.datadoe_account_id),
        account_id=settings.datadoe_account_id or "dd_acct_everleaf_demo",
        delegated_amazon_scopes=DELEGATED_AMAZON_SCOPES,
        total_pushes=db.query(DataDoePushLog).count(),
    )


@router.get("/logs", response_model=list[DataDoePushLogOut], summary="List creative upload pushes to DataDoe")
def list_push_logs(db: Session = Depends(get_db)) -> list[DataDoePushLog]:
    return db.query(DataDoePushLog).order_by(desc(DataDoePushLog.created_at)).limit(50).all()


@router.post(
    "/publish",
    response_model=DataDoePushLogOut,
    summary="Push an AI creative package to Amazon Ads via DataDoe",
)
async def publish_to_datadoe(
    payload: DataDoePublishRequest,
    db: Session = Depends(get_db),
) -> DataDoePushLog:
    creative = db.query(CreativeVariant).filter(CreativeVariant.id == payload.creative_id).first()
    if not creative:
        raise HTTPException(status_code=404, detail="Creative not found")

    if payload.require_approval and creative.approval_status not in {"approved", "published"}:
        raise HTTPException(
            status_code=409,
            detail="Creative requires brand/agency approval before publishing via DataDoe.",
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
