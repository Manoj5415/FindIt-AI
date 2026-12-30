"""Database models.

SQLite is the zero-install demo database. The schema deliberately uses only
portable types (JSON instead of ARRAY/JSONB, no sqlite-only tricks) so the
production switch to PostgreSQL+pgvector or MySQL is a connection-string
change (see README -> 'Going to production').
"""
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from .database import Base


def now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    phone = Column(String(40), default="")
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="user")  # user | admin
    created_at = Column(DateTime(timezone=True), default=now)

    lost_items = relationship("Item", back_populates="reporter", foreign_keys="Item.reporter_id")


class Item(Base):
    __tablename__ = "items"
    id = Column(Integer, primary_key=True)
    reporter_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    type = Column(String(10), nullable=False, index=True)  # lost | found
    title = Column(String(200), nullable=False)
    description = Column(Text, default="")
    category = Column(String(80), default="Other", index=True)
    color = Column(String(60), default="")
    brand = Column(String(80), default="")
    location = Column(String(255), default="", index=True)
    event_at = Column(DateTime(timezone=True), nullable=True)  # when lost/found
    image_path = Column(String(500), default="")  # relative to uploads/
    image_embedding = Column(JSON, nullable=True)
    image_model = Column(String(80), default="")
    text_embedding = Column(JSON, nullable=True)
    text_model = Column(String(80), default="")
    # Private verification material — NEVER serialised to public endpoints.
    private_marks = Column(Text, default="")
    private_contents = Column(Text, default="")
    lockscreen_detail = Column(Text, default="")
    precise_note = Column(Text, default="")
    status = Column(String(20), default="open", index=True)  # open|claimed|verified|returned|closed
    created_at = Column(DateTime(timezone=True), default=now)
    updated_at = Column(DateTime(timezone=True), default=now, onupdate=now)

    reporter = relationship("User", back_populates="lost_items")


class Match(Base):
    __tablename__ = "matches"
    id = Column(Integer, primary_key=True)
    lost_id = Column(Integer, ForeignKey("items.id"), nullable=False, index=True)
    found_id = Column(Integer, ForeignKey("items.id"), nullable=False, index=True)
    image_score = Column(Float, default=0.0)
    text_score = Column(Float, default=0.0)
    category_score = Column(Float, default=0.0)
    location_score = Column(Float, default=0.0)
    date_score = Column(Float, default=0.0)
    color_score = Column(Float, default=0.0)
    final_score = Column(Float, default=0.0, index=True)
    explanation = Column(JSON, default=list)
    notified = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=now)


class Claim(Base):
    __tablename__ = "claims"
    id = Column(Integer, primary_key=True)
    found_item_id = Column(Integer, ForeignKey("items.id"), nullable=False, index=True)
    lost_item_id = Column(Integer, ForeignKey("items.id"), nullable=True)
    claimant_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    answers = Column(JSON, default=list)  # [{key, question, answer, band}]
    verify_score = Column(Float, default=0.0)
    status = Column(String(20), default="pending", index=True)  # pending|verified|rejected|returned
    proof_image_path = Column(String(500), default="")  # optional bill/receipt photo uploaded by claimant
    handover_code = Column(String(12), default="")
    admin_note = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=now)
    decided_at = Column(DateTime(timezone=True), nullable=True)


class Message(Base):
    """One message in a claim's monitored relay thread.

    The two parties never see each other's email/phone: messages are relayed
    through FindIt (in-app + email notification to the recipient when SMTP is
    configured). Blocked messages (contact-info attempts) are stored for the
    admin audit trail but never delivered to the other party.
    """
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True)
    claim_id = Column(Integer, ForeignKey("claims.id"), nullable=False, index=True)
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    recipient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    body = Column(Text, default="")
    is_blocked = Column(Boolean, default=False)
    block_reason = Column(String(120), default="")
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=now)


class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(255), default="")
    body = Column(Text, default="")
    kind = Column(String(40), default="info")  # match | claim | verified | returned | info | points
    item_id = Column(Integer, ForeignKey("items.id"), nullable=True)
    channel = Column(String(20), default="in_app")  # in_app | email | in_app+email
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=now)


class LoyaltyPoint(Base):
    __tablename__ = "loyalty_points"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    points = Column(Integer, nullable=False)  # positive = earned, negative = redeemed
    reason = Column(String(200), nullable=False)
    reference_type = Column(String(40), default="")  # handover | redemption | bonus
    reference_id = Column(Integer, nullable=True)  # claim id / coupon redemption id
    created_at = Column(DateTime(timezone=True), default=now)


class Coupon(Base):
    __tablename__ = "coupons"
    id = Column(Integer, primary_key=True)
    code = Column(String(32), unique=True, index=True, nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, default="")
    points_required = Column(Integer, nullable=False, default=0)
    discount_type = Column(String(20), default="percentage")  # percentage | fixed
    discount_value = Column(Float, default=0.0)
    expiry_date = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime(timezone=True), default=now)


class CouponRedemption(Base):
    __tablename__ = "coupon_redemptions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    coupon_id = Column(Integer, ForeignKey("coupons.id"), nullable=False, index=True)
    redeemed_at = Column(DateTime(timezone=True), default=now)
