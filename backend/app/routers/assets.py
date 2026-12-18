"""Brand & Agency Creative Asset Library routes."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import BrandAsset
from app.schemas import BrandAssetOut

router = APIRouter(prefix="/api/v1/assets", tags=["Asset Library"])

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".mov", ".svg"}


@router.get("", response_model=list[BrandAssetOut], summary="List uploaded brand/agency assets")
def list_assets(
    asset_type: str | None = None,
    db: Session = Depends(get_db),
) -> list[BrandAsset]:
    query = db.query(BrandAsset)
    if asset_type and asset_type.lower() != "all":
        query = query.filter(BrandAsset.asset_type == asset_type)
    return query.order_by(desc(BrandAsset.created_at)).all()


@router.post(
    "/upload",
    response_model=BrandAssetOut,
    summary="Upload a brand photo, lifestyle creative, logo, or video",
)
async def upload_asset(
    file: UploadFile = File(...),
    title: str = Form(default=""),
    brand_name: str = Form(default="Everleaf Outdoor Gear"),
    asset_type: str = Form(default="Product Photo"),
    uploaded_by: str = Form(default="Agency Creative Team"),
    tags: str = Form(default="product,uploaded"),
    db: Session = Depends(get_db),
) -> BrandAsset:
    settings = get_settings()
    uploads_path = Path(settings.uploads_dir)
    uploads_path.mkdir(parents=True, exist_ok=True)

    original_name = Path(file.filename or "asset.png").name
    ext = Path(original_name).suffix.lower() or ".png"
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file extension '{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}",
        )

    safe_name = f"{uuid4().hex[:12]}{ext}"
    dest = uploads_path / safe_name
    content = await file.read()
    if len(content) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Asset exceeds 25 MB upload limit.")
    dest.write_bytes(content)

    parsed_tags = [t.strip().lower() for t in tags.split(",") if t.strip()][:8]
    asset = BrandAsset(
        title=title.strip() or Path(original_name).stem.replace("-", " ").replace("_", " ").title(),
        brand_name=brand_name.strip() or "Everleaf Outdoor Gear",
        asset_type=asset_type,
        mime_type=file.content_type or ("video/mp4" if ext in {".mp4", ".mov"} else "image/png"),
        file_url=f"/uploads/{safe_name}",
        duration_seconds=15 if ext in {".mp4", ".mov"} else None,
        uploaded_by=uploaded_by.strip() or "Agency Creative Team",
        tags=parsed_tags,
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset


@router.delete("/{asset_id}", summary="Delete an uploaded asset")
def delete_asset(asset_id: str, db: Session = Depends(get_db)) -> dict[str, str]:
    asset = db.query(BrandAsset).filter(BrandAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    db.delete(asset)
    db.commit()
    return {"status": "deleted", "id": asset_id}
