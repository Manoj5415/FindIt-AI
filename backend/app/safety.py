"""Anti-cheat safety filter for the monitored message relay.

The most common lost-and-found fraud pattern: a fake claimant moves the real
owner off-platform ("call me on WhatsApp, I'll pay delivery"), then scams.
So messages that contain personal contact details or payment handles are
**blocked, never delivered**, and the attempt is stored for the admin desk.
Both parties keep talking inside FindIt; their email addresses stay hidden.
"""
import re

# Indian mobile: optional +91/91/0 prefix, 10 digits starting 6-9 (spaces/dashes allowed)
PHONE_RE = re.compile(r"(?:\+?91[\s-]?|0)?\b[6-9]\d{4}[\s-]?\d{5}\b")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# UPI ids look like name@okaxis / 98765@paytm / name@okhdfcbank etc.
UPI_RE = re.compile(r"\b[A-Za-z0-9._-]{3,}@[A-Za-z]{2,}\b")
CONTACT_WORDS = [
    "whatsapp", "telegram", "instagram", "snapchat", "facebook", "messenger",
    "call me", "text me", "my number", "my phone", "send me your number",
    "upi id", "gpay", "phonepe", "paytm number", "dm me", "message me on",
]


def detect_contact_info(text: str) -> str | None:
    """Return a short reason if the message tries to share contact/payment
    details (or bypass moderation), else None."""
    if not text or not text.strip():
        return "empty message"
    lowered = text.lower()
    if PHONE_RE.search(text):
        return "phone number"
    if EMAIL_RE.search(text):
        return "email address"
    for word in CONTACT_WORDS:
        if word in lowered:
            return f"off-platform contact ('{word}')"
    for match in UPI_RE.finditer(text):
        handle = match.group(0)
        # emails already caught above; a bare handle@bank-style token is a UPI id
        if not re.search(r"\.(com|in|org|net|io)$", handle.split("@")[-1]):
            return "UPI/payment handle"
    return None
