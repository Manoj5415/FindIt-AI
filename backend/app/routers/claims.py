"""Ownership claims: verification questions -> fuzzy scoring -> admin decision.

The claimant NEVER sees the expected answers. The server regenerates the
canonical questions from the found item's private fields, scores each answer,
and returns only a band (matches / partial / no match) per question.
"""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from .. import matching, safety
from ..database import get_db
from ..models import Claim, Item, Message, User
from ..notifications import create_notification
from ..schemas import ClaimIn, MessageIn
from ..security import get_current_user

router = APIRouter(tags=["claims"])


def claim_public(claim: Claim, db: Session) -> dict:
    found = db.get(Item, claim.found_item_id)
    return {
        "id": claim.id,
        "found_item_id": claim.found_item_id,
        "found_title": found.title if found else "",
        "found_image_url": f"/uploads/{found.image_path}" if found and found.image_path else "",
        "lost_item_id": claim.lost_item_id,
        "claimant_id": claim.claimant_id,
        "answers": claim.answers or [],
        "verify_score": round(claim.verify_score or 0.0, 3),
        "status": claim.status,
        "proof_image_url": f"/uploads/{claim.proof_image_path}" if claim.proof_image_path else "",
        "handover_code": claim.handover_code or "",
        "admin_note": claim.admin_note or "",
        "created_at": claim.created_at.isoformat() if claim.created_at else None,
    }


@router.get("/items/{item_id}/verification-questions")
def verification_questions(item_id: int, db: Session = Depends(get_db)):
    item = db.get(Item, item_id)
    if item is None:
        raise HTTPException(404, "Item not found")
    if item.type != "found":
        raise HTTPException(400, "Only found items can be claimed")
    # Public-safe view: question text only, private answers stripped.
    return [{"key": q["key"], "question": q["question"]} for q in matching.verification_questions(item)]


@router.post("/items/{item_id}/claim", status_code=201)
def create_claim(
    item_id: int, payload: ClaimIn, db: Session = Depends(get_db), current: User = Depends(get_current_user)
):
    item = db.get(Item, item_id)
    if item is None:
        raise HTTPException(404, "Item not found")
    if item.type != "found":
        raise HTTPException(400, "Only found items can be claimed")
    if item.status not in ("open", "claimed"):
        raise HTTPException(409, f"This item is {item.status} and cannot be claimed")
    if item.reporter_id == current.id:
        raise HTTPException(400, "You cannot claim an item you found yourself")
    existing = (
        db.query(Claim)
        .filter(Claim.found_item_id == item.id, Claim.claimant_id == current.id, Claim.status == "pending")
        .first()
    )
    if existing:
        raise HTTPException(409, "You already have a pending claim for this item")

    # Anti-cheat: a rejected claimant cannot keep guessing answers on the
    # same item, and nobody can spray claims across many items at once.
    rejected = (
        db.query(Claim)
        .filter(Claim.found_item_id == item.id, Claim.claimant_id == current.id, Claim.status == "rejected")
        .first()
    )
    if rejected:
        raise HTTPException(409, "Your previous claim on this item was rejected by the desk. If you believe this is a mistake, contact the admin desk.")
    pending_total = db.query(Claim).filter(Claim.claimant_id == current.id, Claim.status == "pending").count()
    if pending_total >= 3:
        raise HTTPException(409, "You already have 3 pending claims. Wait for the desk to decide on those first.")

    lost_item_id = payload.lost_item_id
    if lost_item_id:
        linked = db.get(Item, lost_item_id)
        if linked is None or linked.reporter_id != current.id or linked.type != "lost":
            raise HTTPException(400, "lost_item_id must be one of your own lost reports")

    questions = matching.verification_questions(item)
    total_weight = sum(q["weight"] for q in questions) or 1.0
    verify_score = 0.0
    scored_answers = []
    for q in questions:
        answer = (payload.answers.get(q["key"]) or "").strip()
        score = matching.score_answer(q["private"], answer) if answer else 0.0
        verify_score += score * (q["weight"] / total_weight)
        scored_answers.append({
            "key": q["key"], "question": q["question"], "answer": answer,
            "score": round(score, 3), "band": matching.band(score),
        })

    claim = Claim(
        found_item_id=item.id, lost_item_id=lost_item_id, claimant_id=current.id,
        answers=scored_answers, verify_score=round(verify_score, 4), status="pending",
    )
    db.add(claim)
    item.status = "claimed"
    db.commit()
    db.refresh(claim)

    create_notification(
        db, item.reporter_id, "New ownership claim",
        f"{current.name} claims the found item “{item.title}”. Review after admin verification.",
        kind="claim", item_id=item.id,
    )
    for admin in db.query(User).filter(User.role == "admin").all():
        create_notification(
            db, admin.id, "Claim awaiting verification",
            f"Claim on “{item.title}” scored {int(verify_score * 100)}%. Approve or reject in the admin dashboard.",
            kind="claim", item_id=item.id,
        )
    return claim_public(claim, db)


@router.get("/claims/mine")
def my_claims(db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    rows = db.query(Claim).filter(Claim.claimant_id == current.id).order_by(Claim.created_at.desc()).all()
    return [claim_public(c, db) for c in rows]


@router.get("/claims/incoming")
def incoming_claims(db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    my_found_ids = [i.id for i in db.query(Item.id).filter(Item.reporter_id == current.id, Item.type == "found").all()]
    if not my_found_ids:
        return []
    rows = (
        db.query(Claim).filter(Claim.found_item_id.in_([r[0] for r in my_found_ids]))
        .order_by(Claim.created_at.desc()).all()
    )
    return [claim_public(c, db) for c in rows]


# ---------------------------------------------------------------------------
# Monitored message relay (per claim). Parties never see each other's email
# or phone: messages go through FindIt (in-app + email alert when SMTP is
# configured) and the admin desk can audit every thread. Contact-info
# attempts are blocked by app.safety and stored as evidence, never delivered.
# ---------------------------------------------------------------------------

def _get_thread(db: Session, claim_id: int):
    claim = db.get(Claim, claim_id)
    if claim is None:
        raise HTTPException(404, "Claim not found")
    found = db.get(Item, claim.found_item_id)
    return claim, found


def _can_read(claim, found, user: User) -> bool:
    return user.role == "admin" or user.id == claim.claimant_id or (found is not None and user.id == found.reporter_id)


def _message_out(db: Session, m: Message, viewer: User) -> dict:
    sender = db.get(User, m.sender_id)
    sees_blocked = viewer.role == "admin" or viewer.id == m.sender_id
    withheld = bool(m.is_blocked and not sees_blocked)
    return {
        "id": m.id,
        "sender_id": m.sender_id,
        "sender_name": sender.name if sender else "Unknown",
        "body": "" if withheld else m.body,
        "withheld": withheld,
        "is_blocked": bool(m.is_blocked and sees_blocked),
        "block_reason": m.block_reason or "" if sees_blocked else "",
        "mine": m.sender_id == viewer.id,
        "created_at": m.created_at.isoformat() if m.created_at else None,
    }


@router.post("/claims/{claim_id}/proof")
def attach_proof(
    claim_id: int, photo: UploadFile = File(...),
    db: Session = Depends(get_db), current: User = Depends(get_current_user),
):
    """Claimant attaches a purchase bill / receipt photo as ownership proof.
    The admin desk eyeballs it (name, date, item, amount) before approving;
    it never reaches the other party. OCR auto-check is future scope."""
    from .items import _save_upload

    claim, found = _get_thread(db, claim_id)
    if current.id != claim.claimant_id:
        raise HTTPException(403, "Only the claimant can attach proof to their claim")
    if claim.status not in ("pending", "verified"):
        raise HTTPException(409, "This claim is closed — proof can no longer be attached")
    claim.proof_image_path = _save_upload(photo)
    db.commit()
    db.refresh(claim)
    if found is not None:
        create_notification(db, found.reporter_id, "Purchase bill attached to a claim",
                            f"A bill/receipt photo was attached to a claim on “{found.title}”. The desk will verify it before any handover.",
                            kind="claim", item_id=found.id)
    for admin in db.query(User).filter(User.role == "admin").all():
        create_notification(db, admin.id, "Bill proof attached — please review",
                            f"Claim #{claim.id} now has a bill/receipt photo attached. Check it in the verification queue.",
                            kind="claim", item_id=claim.found_item_id)
    return claim_public(claim, db)


@router.get("/claims/{claim_id}/messages")
def list_messages(claim_id: int, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    claim, found = _get_thread(db, claim_id)
    if not _can_read(claim, found, current):
        raise HTTPException(403, "Only the claimant and the finder can see this conversation")
    rows = db.query(Message).filter(Message.claim_id == claim.id).order_by(Message.created_at.asc()).all()
    # reading the thread marks messages addressed to you as read
    db.query(Message).filter(
        Message.claim_id == claim.id, Message.recipient_id == current.id, Message.is_read == False  # noqa: E712
    ).update({"is_read": True})
    db.commit()
    return [_message_out(db, m, current) for m in rows]


@router.post("/claims/{claim_id}/messages", status_code=201)
def send_message(
    claim_id: int, payload: MessageIn, db: Session = Depends(get_db), current: User = Depends(get_current_user)
):
    claim, found = _get_thread(db, claim_id)
    if found is None:
        raise HTTPException(404, "Item not found")
    if current.role == "admin":
        raise HTTPException(403, "The admin desk monitors conversations but does not join them")
    if not _can_read(claim, found, current):
        raise HTTPException(403, "Only the claimant and the finder can message in this thread")
    if claim.status not in ("pending", "verified"):
        raise HTTPException(409, "This claim is closed, so messaging is closed too")

    recipient_id = found.reporter_id if current.id == claim.claimant_id else claim.claimant_id
    body = payload.body.strip()
    reason = safety.detect_contact_info(body)
    if reason:
        db.add(Message(claim_id=claim.id, sender_id=current.id, recipient_id=recipient_id,
                       body=body, is_blocked=True, block_reason=reason))
        db.commit()  # stored as admin evidence, deliberately NOT delivered
        raise HTTPException(422, f"Message blocked: it looks like it shares {reason}. For your safety, keep all communication inside FindIt — your email and phone stay hidden here.")

    message = Message(claim_id=claim.id, sender_id=current.id, recipient_id=recipient_id, body=body)
    db.add(message)
    db.commit()
    db.refresh(message)
    other = "the finder" if current.id == claim.claimant_id else "the claimant"
    create_notification(
        db, recipient_id, f"New message about “{found.title}”",
        f"{current.name} (as {other}) sent you a message in FindIt: “{body[:140]}”",
        kind="message", item_id=found.id,
    )
    return _message_out(db, message, current)
