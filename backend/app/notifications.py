"""Notification outbox + optional email.

The in-app notification row is ALWAYS written (that's what the bell icon
shows). If SMTP env vars are configured the same message is also emailed;
otherwise the email path is honestly reported as channel='in_app' instead of
pretending mail was sent. Wire Twilio/SMTP keys in .env for production.
"""
import logging
import smtplib
import threading
from email.message import EmailMessage

from sqlalchemy.orm import Session

from .config import settings
from .models import Notification, User

log = logging.getLogger("findit.notify")


def _send_email(to_email: str, subject: str, body: str) -> bool:
    if not settings.smtp_host:
        return False
    try:
        msg = EmailMessage()
        msg["From"] = settings.smtp_from
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body)
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            if settings.smtp_tls:
                smtp.starttls()
            if settings.smtp_user:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(msg)
        return True
    except Exception as exc:  # email must never break the request that triggered it
        log.warning("email send failed: %s", exc)
        return False


def create_notification(db: Session, user_id: int, title: str, body: str, kind: str = "info", item_id=None) -> Notification:
    row = Notification(user_id=user_id, title=title, body=body, kind=kind, item_id=item_id, channel="in_app")
    db.add(row)
    db.commit()
    db.refresh(row)
    user = db.get(User, user_id)
    if user is not None and settings.smtp_host:
        threading.Thread(target=_send_email, args=(user.email, f"[FindIt AI] {title}", body), daemon=True).start()
        row.channel = "in_app+email"
        db.commit()
    return row
