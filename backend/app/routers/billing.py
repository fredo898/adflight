"""Billing, $1/mo Access Plan & 80%-Margin Token Usage Ledger routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import UsageLedgerEntry
from app.schemas import BillingSummaryOut, TokenTopUpRequest, TokenTopUpResponse, UsageLedgerEntryOut
from app.services.billing_service import build_billing_summary, topup_tokens

router = APIRouter(prefix="/api/v1/billing", tags=["Billing & Usage Metering"])


@router.get(
    "/summary",
    response_model=BillingSummaryOut,
    summary="Inspect $1/mo base plan, 80%-margin token rate card (Scraping & Video only), and realized margin",
)
def get_billing_summary(db: Session = Depends(get_db)) -> BillingSummaryOut:
    summary = build_billing_summary(db)
    summary["recent_ledger"] = [
        UsageLedgerEntryOut.model_validate(item) for item in summary["recent_ledger"]
    ]
    return BillingSummaryOut(**summary)


@router.get(
    "/ledger",
    response_model=list[UsageLedgerEntryOut],
    summary="List recent token usage events and prepaid top-ups",
)
def list_usage_ledger(db: Session = Depends(get_db)) -> list[UsageLedgerEntry]:
    return db.query(UsageLedgerEntry).order_by(desc(UsageLedgerEntry.created_at)).limit(50).all()


@router.post(
    "/topup",
    response_model=TokenTopUpResponse,
    summary="Purchase/credit a prepaid usage token pack ($20 / $50 / $100) for Scraping & Video Assets",
)
def purchase_token_pack(
    payload: TokenTopUpRequest,
    db: Session = Depends(get_db),
) -> TokenTopUpResponse:
    added, remaining, entry = topup_tokens(db, payload.pack_id)
    return TokenTopUpResponse(
        pack_id=payload.pack_id,
        tokens_added=added,
        remaining_tokens=remaining,
        ledger_entry=UsageLedgerEntryOut.model_validate(entry),
    )
