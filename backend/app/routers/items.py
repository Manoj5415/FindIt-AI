"""Item reporting, browsing, and match ranking.

Ingest pipeline (the abstract's steps 1-6, implemented literally):
  upload -> preprocess -> image+text embeddings -> store -> similarity search
  against opposite-type reports -> score fusion -> ranked matches ->
  notifications when the confidence threshold is crossed.
"""
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from PIL import Image, ImageOps
from sqlalchemy.orm import Session

from .. import matching
from ..config import settings
from ..database import get_db
from ..embeddings import embed_image, embed_text
from ..matching import item_text
from ..models import Item, User
from ..schemas import StatusIn, item_owner_view, item_public
from ..security import get_current_user, get_optional_user

log = logging.getLogger("findit.items")
router = APIRouter(prefix="/items", tags=["items"])

CATEGORIES = [
    "Electronics", "Bags & Wallets", "Documents & Cards", "Accessories",
    "Books & Stationery", "Clothing", "Keys", "Other",
]


def _parse_dt(value: str | None):
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _save_upload(file: UploadFile) -> str:
    raw = file.file.read()
    if len(raw) > 12 * 1024 * 1024:
        raise HTTPException(413, "Photo is too large (max 12 MB)")
    from io import BytesIO

    try:
        img = Image.open(BytesIO(raw))
        img.verify()
        img = ImageOps.exif_transpose(Image.open(BytesIO(raw))).convert("RGB")
    except Exception:
        raise HTTPException(400, "That file does not look like a valid image")
    img.thumbnail((1200, 1200))
    name = f"{uuid.uuid4().hex}.jpg"
    img.save(settings.upload_dir / name, "JPEG", quality=85)
    return name


@router.get("/categories")
def categories():
    return CATEGORIES


@router.post("", status_code=201)
def create_item(
    type: str = Form(...),
    title: str = Form(...),
    description: str = Form(""),
    category: str = Form("Other"),
    color: str = Form(""),
    brand: str = Form(""),
    location: str = Form(""),
    event_at: str = Form(""),
    private_marks: str = Form(""),
    private_contents: str = Form(""),
    lockscreen_detail: str = Form(""),
    precise_note: str = Form(""),
    photo: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    if type not in ("lost", "found"):
        raise HTTPException(400, "type must be 'lost' or 'found'")
    # Anti-spam: the same person cannot flood the board with duplicate reports.
    my_open = db.query(Item).filter(Item.reporter_id == current.id, Item.type == type, Item.status == "open").all()
    if any(i.title.strip().lower() == title.strip().lower() for i in my_open):
        raise HTTPException(409, "You already have an open report with this title. Open it from My items instead of reposting.")
    image_path = ""
    image_embedding, image_model = None, ""
    if photo is not None and photo.filename:
        image_path = _save_upload(photo)
        try:
            image_embedding, image_model = embed_image(settings.upload_dir / image_path)
        except Exception as exc:  # a bad image must not lose the report itself
            log.warning("image embedding failed for %s: %s", image_path, exc)
    item = Item(
        reporter_id=current.id, type=type, title=title.strip()[:200], description=description.strip(),
        category=category or "Other", color=color.strip(), brand=brand.strip(),
        location=location.strip(), event_at=_parse_dt(event_at), image_path=image_path,
        image_embedding=image_embedding, image_model=image_model,
        private_marks=private_marks.strip(), private_contents=private_contents.strip(),
        lockscreen_detail=lockscreen_detail.strip(), precise_note=precise_note.strip(),
        status="open",
    )
    draft = item  # embed text via a transient copy sharing the same fields
    item.text_embedding, item.text_model = embed_text(item_text(draft))
    db.add(item)
    db.commit()
    db.refresh(item)
    top = matching.persist_matches(db, item, notify=True)
    strong = [m for m in top if m.final_score >= settings.match_threshold]
    return {
        "item": item_owner_view(item, current),
        "match_count": len(top),
        "strong_matches": len(strong),
        "best_score": round(top[0].final_score, 3) if top else 0.0,
    }


@router.get("/mine")
def my_items(db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    rows = db.query(Item).filter(Item.reporter_id == current.id).order_by(Item.created_at.desc()).all()
    return [item_owner_view(r, current) for r in rows]


@router.get("")
def list_items(
    type: str | None = None, category: str | None = None, location: str | None = None,
    q: str | None = None, status_filter: str = "open", limit: int = 120,
    db: Session = Depends(get_db), current: User | None = Depends(get_optional_user),
):
    query = db.query(Item)
    if type in ("lost", "found"):
        query = query.filter(Item.type == type)
    if status_filter != "all":
        query = query.filter(Item.status == status_filter)
    if category:
        query = query.filter(Item.category == category)
    if location:
        query = query.filter(Item.location.ilike(f"%{location}%"))
    if q:
        like = f"%{q}%"
        query = query.filter(Item.title.ilike(like) | Item.description.ilike(like) | Item.color.ilike(like))
    rows = query.order_by(Item.created_at.desc()).limit(limit).all()
    return [item_public(r) for r in rows]


@router.get("/{item_id}")
def get_item(item_id: int, db: Session = Depends(get_db), current: User | None = Depends(get_optional_user)):
    item = db.get(Item, item_id)
    if item is None:
        raise HTTPException(404, "Item not found")
    return item_owner_view(item, current)


@router.get("/{item_id}/matches")
def get_matches(item_id: int, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    item = db.get(Item, item_id)
    if item is None:
        raise HTTPException(404, "Item not found")
    if item.reporter_id != current.id and current.role != "admin":
        raise HTTPException(403, "You can only see matches for your own reports")
    ranked = matching.rank_candidates(db, item, limit=10)
    out = []
    for cand, scores in ranked:
        out.append({
            "item": item_public(cand),
            "scores": scores,
            "confidence": matching.confidence_label(scores["final_score"]),
        })
    return out


@router.patch("/{item_id}/status")
def change_status(payload: StatusIn, item_id: int, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    item = db.get(Item, item_id)
    if item is None:
        raise HTTPException(404, "Item not found")
    if item.reporter_id != current.id and current.role != "admin":
        raise HTTPException(403, "Not your report")
    if payload.status not in ("open", "closed"):
        raise HTTPException(400, "Status must be 'open' or 'closed'")
    item.status = payload.status
    db.commit()
    db.refresh(item)
    return item_owner_view(item, current)
