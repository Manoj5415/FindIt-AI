"""Loyalty points + coupons.

Earned automatically when the admin desk confirms a genuine handover
(see admin.mark_returned). Points can be redeemed for coupons/cashbacks
that the finder can use at partner cafés, stationery stores, mess, etc.
"""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from ..database import get_db
from ..models import Coupon, CouponRedemption, LoyaltyPoint, User
from ..schemas import CouponOut, LoyaltyOut, RedeemIn, RedemptionOut
from ..security import get_current_user

router = APIRouter(prefix="/loyalty", tags=["loyalty"])

POINTS_PER_HANDOVER = 100


@router.get("/balance")
def loyalty_balance(db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    total = db.query(func.sum(LoyaltyPoint.points)).filter(LoyaltyPoint.user_id == current.id).scalar() or 0
    rows = (
        db.query(LoyaltyPoint)
        .filter(LoyaltyPoint.user_id == current.id)
        .order_by(LoyaltyPoint.created_at.desc())
        .limit(20)
        .all()
    )
    recent = [
        LoyaltyOut(
            id=r.id,
            points=r.points,
            reason=r.reason,
            reference_type=r.reference_type,
            reference_id=r.reference_id,
            created_at=r.created_at.isoformat() if r.created_at else None,
        )
        for r in rows
    ]
    return {"total_points": int(total), "recent": recent}


@router.get("/coupons", response_model=list[CouponOut])
def list_coupons(db: Session = Depends(get_db)):
    coupons = db.query(Coupon).filter(Coupon.is_active == True).all()  # noqa: E712
    if not coupons:
        defaults = [
            Coupon(
                code="CAFE50",
                title="Café Voucher",
                description="₹50 off at college café",
                points_required=200,
                discount_type="fixed",
                discount_value=50.0,
            ),
            Coupon(
                code="STATIONERY20",
                title="Stationery 20% off",
                description="20% off at campus stationery store",
                points_required=300,
                discount_type="percentage",
                discount_value=20.0,
            ),
            Coupon(
                code="MEAL100",
                title="Meal Voucher ₹100",
                description="₹100 off at any partner mess",
                points_required=500,
                discount_type="fixed",
                discount_value=100.0,
            ),
            Coupon(
                code="BOOK15",
                title="Bookstore 15% off",
                description="15% off textbooks and notebooks",
                points_required=400,
                discount_type="percentage",
                discount_value=15.0,
            ),
        ]
        db.add_all(defaults)
        db.commit()
        for c in defaults:
            db.refresh(c)
        coupons = defaults
    return [
        CouponOut(
            id=c.id,
            code=c.code,
            title=c.title,
            description=c.description,
            points_required=c.points_required,
            discount_type=c.discount_type,
            discount_value=c.discount_value,
            expiry_date=c.expiry_date.isoformat() if c.expiry_date else None,
            is_active=c.is_active,
        )
        for c in coupons
    ]


@router.post("/redeem", response_model=RedemptionOut)
def redeem_coupon(payload: RedeemIn, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    code = payload.coupon_code.strip().upper()
    coupon = db.query(Coupon).filter(Coupon.code == code, Coupon.is_active == True).first()  # noqa: E712
    if coupon is None:
        raise HTTPException(404, "Coupon not found or inactive")
    if coupon.expiry_date and coupon.expiry_date < datetime.now(timezone.utc):
        raise HTTPException(400, "Coupon has expired")
    total = db.query(func.sum(LoyaltyPoint.points)).filter(LoyaltyPoint.user_id == current.id).scalar() or 0
    if int(total) < coupon.points_required:
        raise HTTPException(400, f"Not enough points. You have {int(total)}, need {coupon.points_required}")
    db.add(
        LoyaltyPoint(
            user_id=current.id,
            points=-coupon.points_required,
            reason=f"Redeemed {coupon.code}",
            reference_type="redemption",
            reference_id=coupon.id,
        )
    )
    redemption = CouponRedemption(user_id=current.id, coupon_id=coupon.id)
    db.add(redemption)
    db.commit()
    db.refresh(redemption)
    new_total = int(total) - coupon.points_required
    return RedemptionOut(
        id=redemption.id,
        coupon_code=coupon.code,
        title=coupon.title,
        points_required=coupon.points_required,
        redeemed_at=redemption.redeemed_at.isoformat() if redemption.redeemed_at else None,
    )


@router.get("/redemptions", response_model=list[RedemptionOut])
def my_redemptions(db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    rows = (
        db.query(CouponRedemption)
        .filter(CouponRedemption.user_id == current.id)
        .order_by(CouponRedemption.redeemed_at.desc())
        .all()
    )
    out = []
    for r in rows:
        c = db.get(Coupon, r.coupon_id)
        out.append(
            RedemptionOut(
                id=r.id,
                coupon_code=c.code if c else "unknown",
                title=c.title if c else "",
                points_required=c.points_required if c else 0,
                redeemed_at=r.redeemed_at.isoformat() if r.redeemed_at else None,
            )
        )
    return out
