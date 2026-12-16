from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Notification, User
from ..security import get_current_user

router = APIRouter(prefix="/notifications", tags=["notifications"])


def _out(n: Notification) -> dict:
    return {
        "id": n.id, "title": n.title, "body": n.body, "kind": n.kind,
        "item_id": n.item_id, "channel": n.channel, "is_read": bool(n.is_read),
        "created_at": n.created_at.isoformat() if n.created_at else None,
    }


@router.get("")
def list_notifications(db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    rows = (
        db.query(Notification).filter(Notification.user_id == current.id)
        .order_by(Notification.created_at.desc()).limit(100).all()
    )
    return [_out(n) for n in rows]


@router.get("/unread-count")
def unread_count(db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    count = db.query(Notification).filter(Notification.user_id == current.id, Notification.is_read == False).count()  # noqa: E712
    return {"unread": count}


@router.patch("/{notification_id}/read")
def mark_read(notification_id: int, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    row = db.get(Notification, notification_id)
    if row is None or row.user_id != current.id:
        raise HTTPException(404, "Notification not found")
    row.is_read = True
    db.commit()
    return _out(row)


@router.post("/read-all")
def mark_all_read(db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    db.query(Notification).filter(Notification.user_id == current.id, Notification.is_read == False).update({"is_read": True})  # noqa: E712
    db.commit()
    return {"ok": True}
