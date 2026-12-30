"""Database layer — supports SQLite (SQLAlchemy) or MongoDB (pymongo).

Set FINDIT_DATABASE_TYPE=mongodb and FINDIT_MONGODB_URL=mongodb://localhost:27017
to use your local MongoDB instead of SQLite.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from .config import settings

# MongoDB adapter (lazy import — only needed when FINDIT_DATABASE_TYPE=mongodb)
try:
    from pymongo import MongoClient
    from .mongodb_adapter import MongoSession
    _MONGO_AVAILABLE = True
except Exception:
    _MONGO_AVAILABLE = False

# ---------------------------------------------------------------------------
# SQLAlchemy (used when FINDIT_DATABASE_TYPE=sqlite)
# ---------------------------------------------------------------------------
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()


# ---------------------------------------------------------------------------
# MongoDB (used when FINDIT_DATABASE_TYPE=mongodb)
# ---------------------------------------------------------------------------
_mongo_client = None
_mongo_session = None


def get_mongo_session():
    global _mongo_client, _mongo_session
    if not _MONGO_AVAILABLE:
        raise RuntimeError("pymongo not installed. Run: pip install pymongo")
    if _mongo_client is None:
        _mongo_client = MongoClient(settings.mongodb_url)
        _mongo_db = _mongo_client[settings.mongodb_db]
        _mongo_session = MongoSession(_mongo_db)
    return _mongo_session


# ---------------------------------------------------------------------------
# Session / dependency
# ---------------------------------------------------------------------------
def get_db():
    """Yields a SQLAlchemy Session (sqlite) or a MongoSession (mongodb)."""
    if settings.database_type == "mongodb":
        yield get_mongo_session()
    else:
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()


def init_db():
    """Create all tables/collections on startup."""
    from . import models  # noqa: F401  (registers SQLAlchemy tables)
    Base.metadata.create_all(bind=engine)

    if settings.database_type == "mongodb":
        md = get_mongo_session()._db
        md["users"].create_index("email", unique=True)
        md["items"].create_index("type")
        md["items"].create_index("category")
        md["items"].create_index("status")
        md["claims"].create_index("found_item_id")
        md["claims"].create_index("claimant_id")
        md["claims"].create_index("status")
        md["loyalty_points"].create_index("user_id")
        md["coupons"].create_index("code", unique=True)
        md["coupon_redemptions"].create_index("user_id")


def clear_database():
    """Delete all user data (keep schema). Returns counts deleted."""
    from . import models

    if settings.database_type == "mongodb":
        md = get_mongo_session()._db
        counts = {}
        for coll in (
            "coupon_redemptions",
            "loyalty_points",
            "messages",
            "notifications",
            "claims",
            "matches",
            "items",
            "users",
        ):
            res = md[coll].delete_many({})
            counts[coll] = res.deleted_count
        return counts

    # SQLite — delete rows in dependency order
    db = SessionLocal()
    try:
        counts = {}
        for model in (
            models.CouponRedemption,
            models.LoyaltyPoint,
            models.Message,
            models.Notification,
            models.Claim,
            models.Match,
            models.Item,
            models.User,
        ):
            name = model.__tablename__
            res = db.query(model).delete()
            counts[name] = res
        db.commit()
        return counts
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Init / clear
# ---------------------------------------------------------------------------
def init_db():
    """Create all tables/collections on startup."""
    from . import models  # noqa: F401  (registers SQLAlchemy tables)
    Base.metadata.create_all(bind=engine)

    if settings.database_type == "mongodb":
        md = get_mongo_db()
        md["users"].create_index("email", unique=True)
        md["items"].create_index("type")
        md["items"].create_index("category")
        md["items"].create_index("status")
        md["claims"].create_index("found_item_id")
        md["claims"].create_index("claimant_id")
        md["claims"].create_index("status")
        md["loyalty_points"].create_index("user_id")
        md["coupons"].create_index("code", unique=True)
        md["coupon_redemptions"].create_index("user_id")


def clear_database():
    """Delete all user data (keep schema). Returns counts deleted."""
    from . import models

    if settings.database_type == "mongodb":
        md = get_mongo_db()
        counts = {}
        for coll in (
            "coupon_redemptions",
            "loyalty_points",
            "messages",
            "notifications",
            "claims",
            "matches",
            "items",
            "users",
        ):
            res = md[coll].delete_many({})
            counts[coll] = res.deleted_count
        return counts

    # SQLite — delete rows in dependency order
    db = SessionLocal()
    try:
        counts = {}
        for model in (
            models.CouponRedemption,
            models.LoyaltyPoint,
            models.Message,
            models.Notification,
            models.Claim,
            models.Match,
            models.Item,
            models.User,
        ):
            name = model.__tablename__
            res = db.query(model).delete()
            counts[name] = res
        db.commit()
        return counts
    finally:
        db.close()
