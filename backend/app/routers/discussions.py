"""In-depth Brand & Agency Creative Discussion & Annotation routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import CreativeThread, CreativeVariant, ThreadMessage
from app.schemas import (
    CreativeThreadCreate,
    CreativeThreadOut,
    CreativeThreadStatusUpdate,
    ThreadMessageCreate,
    ThreadMessageOut,
)

router = APIRouter(prefix="/api/v1/discussions", tags=["Brand & Agency Discussions"])


@router.get("", response_model=list[CreativeThreadOut], summary="List creative discussion threads")
def list_threads(
    creative_id: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
) -> list[CreativeThread]:
    query = db.query(CreativeThread).options(joinedload(CreativeThread.messages))
    if creative_id:
        query = query.filter(CreativeThread.creative_id == creative_id)
    if status and status.lower() != "all":
        query = query.filter(CreativeThread.status == status)
    return query.order_by(desc(CreativeThread.updated_at)).all()


@router.post(
    "",
    response_model=CreativeThreadOut,
    summary="Start a brand & agency creative review thread",
)
def create_thread(
    payload: CreativeThreadCreate,
    db: Session = Depends(get_db),
) -> CreativeThread:
    creative = db.query(CreativeVariant).filter(CreativeVariant.id == payload.creative_id).first()
    if not creative:
        raise HTTPException(status_code=404, detail="Target creative not found")

    thread = CreativeThread(
        creative_id=payload.creative_id,
        title=payload.title,
        topic=payload.topic,
        status="open",
        brand_stakeholder=payload.brand_stakeholder,
        agency_lead=payload.agency_lead,
    )
    db.add(thread)
    db.flush()

    if payload.initial_message:
        msg = ThreadMessage(
            thread_id=thread.id,
            author_name=payload.initial_message.author_name,
            author_role=payload.initial_message.author_role,
            body=payload.initial_message.body,
            pin_x=payload.initial_message.pin_x,
            pin_y=payload.initial_message.pin_y,
            pin_label=payload.initial_message.pin_label,
            decision_tag=payload.initial_message.decision_tag,
        )
        db.add(msg)

    db.commit()
    return (
        db.query(CreativeThread)
        .options(joinedload(CreativeThread.messages))
        .filter(CreativeThread.id == thread.id)
        .one()
    )


@router.post(
    "/{thread_id}/messages",
    response_model=ThreadMessageOut,
    summary="Post a comment or pinned creative annotation into a review thread",
)
def add_thread_message(
    thread_id: str,
    payload: ThreadMessageCreate,
    db: Session = Depends(get_db),
) -> ThreadMessage:
    thread = db.query(CreativeThread).filter(CreativeThread.id == thread_id).first()
    if not thread:
        raise HTTPException(status_code=404, detail="Discussion thread not found")

    msg = ThreadMessage(
        thread_id=thread.id,
        author_name=payload.author_name,
        author_role=payload.author_role,
        body=payload.body,
        pin_x=payload.pin_x,
        pin_y=payload.pin_y,
        pin_label=payload.pin_label,
        decision_tag=payload.decision_tag,
    )
    db.add(msg)

    # Sync creative & thread state automatically when a stakeholder signs off or requests changes
    creative = db.query(CreativeVariant).filter(CreativeVariant.id == thread.creative_id).first()
    if payload.decision_tag == "approved":
        thread.status = "approved"
        if creative:
            creative.approval_status = "approved"
    elif payload.decision_tag == "request_changes":
        thread.status = "changes_requested"
        if creative:
            creative.approval_status = "changes_requested"

    db.commit()
    db.refresh(msg)
    return msg


@router.patch(
    "/{thread_id}/status",
    response_model=CreativeThreadOut,
    summary="Transition discussion review status (open, changes_requested, approved, resolved)",
)
def update_thread_status(
    thread_id: str,
    payload: CreativeThreadStatusUpdate,
    db: Session = Depends(get_db),
) -> CreativeThread:
    thread = (
        db.query(CreativeThread)
        .options(joinedload(CreativeThread.messages))
        .filter(CreativeThread.id == thread_id)
        .first()
    )
    if not thread:
        raise HTTPException(status_code=404, detail="Discussion thread not found")
    thread.status = payload.status
    creative = db.query(CreativeVariant).filter(CreativeVariant.id == thread.creative_id).first()
    if creative and payload.status in {"approved", "changes_requested"}:
        creative.approval_status = payload.status
    db.commit()
    db.refresh(thread)
    return thread
