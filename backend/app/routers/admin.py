"""Admin dashboard API: stats, claim decisions, handover/return closure."""
import secrets
import string
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import Claim, Item, LoyaltyPoint, Match, Message, Notification, User
from ..notifications import create_notification
from ..routers.claims import claim_public
from ..database import clear_database
from ..schemas import ClaimDecisionIn, ReturnIn, item_public
from ..security import get_admin_user

router = APIRouter(prefix="/admin", tags=["admin"])


def _handover_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(6))


@router.get("/stats")
def stats(db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    items = db.query(Item).all()
    by_status: dict[str, int] = {}
    by_type: dict[str, int] = {}
    for it in items:
        by_status[it.status] = by_status.get(it.status, 0) + 1
        by_type[it.type] = by_type.get(it.type, 0) + 1
    returned = by_status.get("returned", 0)
    strong_matches = db.query(Match).filter(Match.final_score >= settings.match_threshold).count()
    return {
        "total_items": len(items),
        "total_users": db.query(User).count(),
        "lost": by_type.get("lost", 0),
        "found": by_type.get("found", 0),
        "by_status": by_status,
        "returned": returned,
        "recovery_rate": round(100.0 * returned / len(items), 1) if items else 0.0,
        "strong_matches": strong_matches,
        "pending_claims": db.query(Claim).filter(Claim.status == "pending").count(),
        "pending_notifications": db.query(Notification).filter(Notification.is_read == False).count(),  # noqa: E712
        "recent_items": [item_public(i) for i in sorted(items, key=lambda x: x.created_at, reverse=True)[:8]],
        "recent_claims": [
            claim_public(c, db)
            for c in db.query(Claim).order_by(Claim.created_at.desc()).limit(8).all()
        ],
    }


@router.get("/items")
def all_items(status_filter: str | None = None, db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    q = db.query(Item)
    if status_filter:
        q = q.filter(Item.status == status_filter)
    return [item_public(i) for i in q.order_by(Item.created_at.desc()).all()]


@router.get("/claims")
def all_claims(db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    rows = db.query(Claim).order_by(Claim.created_at.desc()).all()
    out = []
    for c in rows:
        data = claim_public(c, db)
        claimant = db.get(User, c.claimant_id)
        data["claimant_name"] = claimant.name if claimant else "Unknown"
        data["claimant_email"] = claimant.email if claimant else ""
        # Trust history: helps the desk spot serial false claimants.
        mine = db.query(Claim).filter(Claim.claimant_id == c.claimant_id).all()
        data["claimant_stats"] = {
            "total": len(mine),
            "returned": sum(1 for x in mine if x.status == "returned"),
            "rejected": sum(1 for x in mine if x.status == "rejected"),
            "pending": sum(1 for x in mine if x.status == "pending"),
        }
        data["blocked_attempts"] = db.query(Message).filter(
            Message.claim_id == c.id, Message.is_blocked == True  # noqa: E712
        ).count()
        out.append(data)
    return out


@router.get("/claims/{claim_id}/messages")
def admin_thread(claim_id: int, db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    """Full monitored thread for the desk, including blocked attempts."""
    claim = db.get(Claim, claim_id)
    if claim is None:
        raise HTTPException(404, "Claim not found")
    rows = db.query(Message).filter(Message.claim_id == claim.id).order_by(Message.created_at.asc()).all()
    out = []
    for m in rows:
        sender = db.get(User, m.sender_id)
        out.append({
            "id": m.id, "sender_id": m.sender_id,
            "sender_name": sender.name if sender else "Unknown",
            "body": m.body, "is_blocked": bool(m.is_blocked),
            "block_reason": m.block_reason or "", "is_read": bool(m.is_read),
            "created_at": m.created_at.isoformat() if m.created_at else None,
        })
    return out


@router.patch("/claims/{claim_id}")
def decide_claim(
    claim_id: int, payload: ClaimDecisionIn, db: Session = Depends(get_db), admin: User = Depends(get_admin_user)
):
    claim = db.get(Claim, claim_id)
    if claim is None:
        raise HTTPException(404, "Claim not found")
    if claim.status != "pending":
        raise HTTPException(409, f"Claim already {claim.status}")
    found = db.get(Item, claim.found_item_id)
    if payload.action == "approve":
        claim.status = "verified"
        claim.handover_code = _handover_code()
        claim.admin_note = payload.admin_note
        claim.decided_at = datetime.now(timezone.utc)
        if found:
            found.status = "verified"
        db.commit()
        db.refresh(claim)
        create_notification(
            db, claim.claimant_id, "Ownership verified — handover code ready",
            f"Your claim for “{found.title if found else 'the item'}” is verified. "
            f"Show this handover code at the desk: {claim.handover_code}",
            kind="verified", item_id=claim.found_item_id,
        )
        if found:
            create_notification(
                db, found.reporter_id, "Claim verified",
                f"Ownership of “{found.title}” was verified. Please hand it over after checking the handover code.",
                kind="verified", item_id=found.id,
            )
    elif payload.action == "reject":
        claim.status = "rejected"
        claim.admin_note = payload.admin_note
        claim.decided_at = datetime.now(timezone.utc)
        if found and found.status == "claimed":
            found.status = "open"
        db.commit()
        db.refresh(claim)
        create_notification(
            db, claim.claimant_id, "Claim not approved",
            f"Your claim for “{found.title if found else 'the item'}” was not approved. {payload.admin_note}".strip(),
            kind="claim", item_id=claim.found_item_id,
        )
    else:
        raise HTTPException(400, "action must be 'approve' or 'reject'")
    return claim_public(claim, db)


@router.post("/items/{item_id}/return")
def mark_returned(
    item_id: int, payload: ReturnIn, db: Session = Depends(get_db), admin: User = Depends(get_admin_user)
):
    found = db.get(Item, item_id)
    if found is None:
        raise HTTPException(404, "Item not found")
    code = (payload.handover_code or "").strip().upper()
    claim = (
        db.query(Claim)
        .filter(Claim.found_item_id == item_id, Claim.status == "verified", Claim.handover_code == code)
        .first()
    )
    if claim is None:
        raise HTTPException(400, "Invalid handover code, or no verified claim for this item")

    claim.status = "returned"
    found.status = "returned"
    lost = db.get(Item, claim.lost_item_id) if claim.lost_item_id else None
    if lost:
        lost.status = "returned"
    db.commit()

    # Award loyalty points to the honest finder
    finder = db.get(User, found.reporter_id)
    db.add(
        LoyaltyPoint(
            user_id=finder.id,
            points=100,
            reason=f"Handover: {found.title}",
            reference_type="handover",
            reference_id=claim.id,
        )
    )
    db.commit()
    create_notification(
        db, finder.id, "Loyalty points earned!",
        f"You earned 100 loyalty points for returning “{found.title}”. Redeem them for coupons in Rewards.",
        kind="points", item_id=found.id,
    )

    title = found.title
    create_notification(db, claim.claimant_id, "Item returned",
                        f"“{title}” has been marked returned. Case closed — thanks for using FindIt AI.",
                        kind="returned", item_id=found.id)
    create_notification(db, found.reporter_id, "Item handed over",
                        f"“{title}” was handed back to its verified owner. Case closed.",
                        kind="returned", item_id=found.id)
    return {"ok": True, "claim": claim_public(claim, db)}


@router.post("/reset-database")
def reset_database(db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    """Clear ALL data (items, users, claims, loyalty, coupons, etc.) — admin only."""
    counts = clear_database()
    return {"ok": True, "deleted": counts}
