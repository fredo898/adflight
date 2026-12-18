"""Public shareable creative review link routes (for Monday.com, Notion, Slack, Email)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import CreativeVariant
from app.schemas import CreativeVariantOut, PublicReviewDecision

router = APIRouter(prefix="/api/v1/review", tags=["Shareable Creative Approvals"])


@router.get(
    "/{share_token}",
    response_model=CreativeVariantOut,
    summary="Fetch a single creative by its shareable review link token",
)
def get_creative_by_share_token(share_token: str, db: Session = Depends(get_db)) -> CreativeVariant:
    creative = (
        db.query(CreativeVariant)
        .filter(CreativeVariant.share_token == share_token)
        .first()
    )
    if not creative:
        raise HTTPException(status_code=404, detail="Review link not found or expired")
    return creative


@router.post(
    "/{share_token}/decision",
    response_model=CreativeVariantOut,
    summary="Submit an Approve or Not Approved decision from a shareable review link",
)
def submit_public_review_decision(
    share_token: str,
    payload: PublicReviewDecision,
    db: Session = Depends(get_db),
) -> CreativeVariant:
    creative = (
        db.query(CreativeVariant)
        .filter(CreativeVariant.share_token == share_token)
        .first()
    )
    if not creative:
        raise HTTPException(status_code=404, detail="Review link not found or expired")

    creative.approval_status = payload.decision
    note_prefix = f"[{payload.reviewer_name}] " if payload.reviewer_name else ""
    if payload.reviewer_note:
        creative.reviewer_note = f"{note_prefix}{payload.reviewer_note.strip()}"
    else:
        creative.reviewer_note = (
            f"{note_prefix}Marked {'Approved' if payload.decision == 'approved' else 'Not Approved'} via share link."
        )
    db.commit()
    db.refresh(creative)
    return creative
