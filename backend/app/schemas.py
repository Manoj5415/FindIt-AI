from typing import Optional

from pydantic import BaseModel, Field
class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str
    password: str = Field(min_length=6, max_length=128)
    phone: str = ""


class LoginIn(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    phone: str = ""
    role: str = "user"


def user_out(u) -> dict:
    return {"id": u.id, "name": u.name, "email": u.email, "phone": u.phone or "", "role": u.role}


def item_public(item) -> dict:
    """Public-safe serialisation: private verification fields never leave the server."""
    return {
        "id": item.id,
        "type": item.type,
        "title": item.title,
        "description": item.description or "",
        "category": item.category or "Other",
        "color": item.color or "",
        "brand": item.brand or "",
        "location": item.location or "",
        "event_at": item.event_at.isoformat() if item.event_at else None,
        "image_url": f"/uploads/{item.image_path}" if item.image_path else "",
        "status": item.status,
        "reporter_id": item.reporter_id,
        "reporter_name": item.reporter.name if item.reporter else "Unknown",
        "created_at": item.created_at.isoformat() if item.created_at else None,
        # only the owner/admin see these through the owner endpoint flag in routers
        "has_photo": bool(item.image_path),
    }


def item_owner_view(item, current_user) -> dict:
    data = item_public(item)
    if current_user is not None and (current_user.id == item.reporter_id or current_user.role == "admin"):
        data.update({
            "private_marks": item.private_marks or "",
            "private_contents": item.private_contents or "",
            "lockscreen_detail": item.lockscreen_detail or "",
            "precise_note": item.precise_note or "",
        })
    return data


class ClaimIn(BaseModel):
    answers: dict[str, str] = Field(default_factory=dict)  # key -> answer text
    lost_item_id: Optional[int] = None


class ClaimDecisionIn(BaseModel):
    action: str  # approve | reject
    admin_note: str = ""


class ReturnIn(BaseModel):
    handover_code: str


class StatusIn(BaseModel):
    status: str  # open | closed


class MessageIn(BaseModel):
    body: str = Field(min_length=1, max_length=2000)


class LoyaltyOut(BaseModel):
    id: int
    points: int
    reason: str
    reference_type: str
    reference_id: Optional[int] = None
    created_at: Optional[str] = None


class CouponOut(BaseModel):
    id: int
    code: str
    title: str
    description: str
    points_required: int
    discount_type: str
    discount_value: float
    expiry_date: Optional[str] = None
    is_active: bool


class RedeemIn(BaseModel):
    coupon_code: str


class RedemptionOut(BaseModel):
    id: int
    coupon_code: str
    title: str
    points_required: int
    redeemed_at: Optional[str] = None
