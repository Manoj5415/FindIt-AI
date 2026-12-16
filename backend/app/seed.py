"""Seed demo users + 8 matched lost/found pairs + 3 unpaired reports.

Run:  set FINDIT_AUTO_SEED=1 (default) and start the server, or
      python -m app.seed          (from backend/)
Demo logins are printed by the server on first boot. Change them in prod.
"""
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .config import settings
from .database import SessionLocal
from .embeddings import embed_image, embed_text
from .matching import item_text, persist_matches
from .models import Item, User
from .security import hash_password
from .demo_images import DRAWERS, make_image

NOW = datetime.now(timezone.utc)
# Real photographs fetched by fetch_real_photos.py (see seed_photos/CREDITS.md).
# Slots without a real photo (the ID-card pair — real ID photos are a privacy
# no-no) fall back to the drawn sample image.
SEED_PHOTOS = Path(__file__).resolve().parent.parent / "seed_photos"


def _user(db, name, email, password, phone="", role="user"):
    u = db.query(User).filter(User.email == email).first()
    if u:
        return u
    u = User(name=name, email=email, phone=phone, password_hash=hash_password(password), role=role)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


# (kind, primary, accent, cracked) per pair; descriptions below are deliberately
# paraphrased between the lost and found side, like real users write them.
KEYS_BLUE = (13, 71, 161)
PAIRS = [
    dict(kind="wallet", primary=(38, 32, 28), accent=(217, 164, 65), cracked=False,
         title_lost="Black wallet with white sticker", title_found="Dark bifold wallet at library",
         desc_lost="Black leather bifold wallet lost near Central Library steps. Small round white star sticker on the front flap. Contains cash and my canteen card.",
         desc_found="Dark leather wallet handed in at the library entrance desk. It has a round white sticker on the front. Owner can confirm what is inside.",
         cat="Bags & Wallets", color="Black", brand="Generic leather", loc_lost="Central Library entrance", loc_found="Central Library entrance desk",
         marks="Round white sticker with a gold star on the front flap, scratch on the back-right corner",
         contents="Two 500-rupee notes and a blue canteen card in the second slot", lock=""),
    dict(kind="phone", primary=(66, 133, 244), accent=(46, 125, 50), cracked=True,
         title_lost="Blue phone lost in hostel corridor", title_found="Phone with mountain wallpaper",
         desc_lost="My blue-backed smartphone went missing in the hostel corridor on the 2nd floor. The bottom-right corner of the screen is cracked. Lock screen shows mountain wallpaper with 9:41 time.",
         desc_found="Smartphone with blue back cover found in 2nd floor hostel corridor near Room 214. Screen shows mountain wallpaper. Bottom corner looks cracked.",
         cat="Electronics", color="Blue", brand="Android phone", loc_lost="Boys Hostel 2nd floor corridor", loc_found="Boys Hostel, 2nd floor near Room 214",
         marks="Crack in the bottom-right corner of the screen, blue back cover with peeling sticker",
         contents="", lock="Mountain wallpaper at 9:41, name on lock screen says Aarav"),
    dict(kind="backpack", primary=(165, 30, 35), accent=(40, 40, 45), cracked=False,
         title_lost="Red backpack missing from canteen", title_found="Reddish school bag near canteen counter",
         desc_lost="Red and maroon backpack left at the canteen seating area around lunch. Front pocket has my lab record book, side pocket had a steel bottle.",
         desc_found="Red school bag found near the canteen counter tables after lunch. Front pocket seems to have books. A bottle was in the side pocket.",
         cat="Bags & Wallets", color="Red", brand="American Tourister style", loc_lost="College Canteen seating area", loc_found="College Canteen counter",
         marks="Torn left strap stitching, small torn flag patch on the front pocket",
         contents="Engineering lab record book and a blue steel bottle in the side pocket", lock=""),
    dict(kind="bottle", primary=(21, 101, 192), accent=(230, 81, 0), cracked=False,
         title_lost="Blue steel bottle lost somewhere in college", title_found="Blue steel water bottle found in class",
         desc_lost="Blue steel water bottle (500 ml) forgotten in a classroom on the 2nd floor after the 10 AM lecture. Orange cap ring, STEEL label. I honestly don't remember the exact room.",
         desc_found="Steel bottle with blue body and orange cap found on a bench in B204 after the morning lecture.",
         cat="Accessories", color="Blue", brand="Steel bottle 500ml", loc_lost="", loc_found="Classroom B204 bench",
         marks="Small dent near the base and a scratch through the label", contents="", lock=""),
    dict(kind="umbrella", primary=(33, 33, 33), accent=(198, 40, 40), cracked=False,
         title_lost="Black umbrella lost near admin block", title_found="Black umbrella at admin office",
         desc_lost="Plain black umbrella with a red curved handle, left near the admin block steps during the rain at 4 PM.",
         desc_found="Black umbrella with red J-handle found at the admin office steps. It was still wet.",
         cat="Accessories", color="Black", brand="", loc_lost="Admin Block steps", loc_found="Admin Block office",
         marks="Red curved handle with a small white thread tied near the shaft", contents="", lock=""),
    dict(kind="idcard", primary=(240, 244, 250), accent=(21, 101, 192), cracked=False,
         title_lost="Student ID card missing", title_found="Student ID card found at admin office",
         desc_lost="My student ID card in a blue holder slipped out near the admin office queue. Gender/name starts with Aarav.",
         desc_found="Student ID card found near the admin office queue this morning. Blue header, photo on the left.",
         cat="Documents & Cards", color="Blue/White", brand="College ID", loc_lost="Admin office queue", loc_found="Admin office queue",
         marks="Name Aarav Rao, roll number ending 047, blue lanyard hole worn on the top edge", contents="", lock=""),
    dict(kind="earbuds", primary=(245, 245, 247), accent=(120, 130, 140), cracked=False,
         title_lost="White earbuds case lost in CS Lab 3", title_found="White earbuds case found in lab",
         desc_lost="White wireless earbuds charging case lost in Computer Lab 3, seat near the window. Green LED on the front.",
         desc_found="White earbuds case found in CS Lab 3 near the window seats after the practical session.",
         cat="Electronics", color="White", brand="Wireless earbuds", loc_lost="Computer Lab 3, window seat", loc_found="Computer Lab 3",
         marks="Small black dot sticker on the lid and a tiny scratch near the hinge", contents="Two white earbuds inside", lock=""),
    # has_photo_lost=False: demonstrates the "owner has no usable photo" scenario —
    # matching still ranks the true pair #1 on description + place + date alone.
    dict(kind="sunglasses", primary=(30, 30, 34), accent=(62, 39, 35), cracked=False, has_photo_lost=False,
         title_lost="Brown sunglasses lost at cafeteria", title_found="Sunglasses found at cafeteria table",
         desc_lost="Brown-framed sunglasses left on a cafeteria table near the billing counter around 1 PM.",
         desc_found="Brown frame sunglasses found on a cafeteria table close to the billing counter.",
         cat="Accessories", color="Brown", brand="", loc_lost="Cafeteria, near billing counter", loc_found="Cafeteria table, billing counter",
         marks="Left temple arm has a small white paint dot near the hinge", contents="", lock=""),
]

SINGLES = [
    dict(kind="umbrella_red", primary=(183, 28, 28), accent=(25, 25, 25), title="Red umbrella found at metro station",
         desc="Bright red umbrella found on a bench at MG Road Metro Station platform 1 in the evening.",
         cat="Accessories", color="Red", brand="", loc="MG Road Metro Station, Platform 1", typ="found",
         marks="Silver tip and a black strap with white text", contents=""),
    dict(kind="keys", primary=(176, 141, 87), accent=(90, 90, 90), title="Keys lost at sports complex",
         desc="A set of 3 keys on a big steel ring, lost somewhere around the sports complex running track.",
         cat="Keys", color="Silver/Gold", brand="", loc="Sports Complex running track", typ="lost",
         marks="Two keys and one small brass key, red thread on the ring", contents=""),
    dict(kind="notebook", primary=(25, 47, 85), accent=(198, 40, 40), title="Engineering notebook found in library",
         desc="Blue engineering notebook with handwritten notes found on a library desk in the evening batch.",
         cat="Books & Stationery", color="Blue", brand="", loc="Central Library reading hall", typ="found",
         marks="Name scribbled inside the back cover, torn page corner near the end", contents="Handwritten maths/eng notes"),
]


def _make_item(db, reporter, typ, title, desc, cat, color, brand, loc, days_ago,
               kind, primary, accent, cracked, marks="", contents="", lock="", variant=0, has_photo=True):
    if not has_photo:
        fname, img_vec, img_model = "", None, ""
    else:
        slot = f"{kind}_{typ}"
        fname = f"seed-{slot}.jpg"
        dest = settings.upload_dir / fname
        src = SEED_PHOTOS / f"{slot}.jpg"
        if src.exists():
            shutil.copyfile(src, dest)  # real photograph
        else:
            draw_kind = kind if kind in DRAWERS else kind.split("_")[0]
            make_image(draw_kind, primary, accent, variant, dest, cracked=cracked)
        img_vec, img_model = embed_image(dest)
    item = Item(
        reporter_id=reporter.id, type=typ, title=title, description=desc, category=cat,
        color=color, brand=brand, location=loc, event_at=NOW - timedelta(days=days_ago),
        image_path=fname, image_embedding=img_vec, image_model=img_model,
        private_marks=marks, private_contents=contents, lockscreen_detail=lock, status="open",
    )
    item.text_embedding, item.text_model = embed_text(item_text(item))
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def run_seed(db=None) -> dict:
    own_session = db is None
    db = db or SessionLocal()
    try:
        admin = _user(db, "Lost & Found Desk", "admin@findit.ai", "admin123", role="admin")
        aarav = _user(db, "Aarav Rao", "aarav@demo.in", "demo123", phone="+91 90000 11111")
        priya = _user(db, "Priya Nair", "priya@demo.in", "demo123", phone="+91 90000 22222")
        rohan = _user(db, "Rohan Verma", "rohan@demo.in", "demo123")
        sneha = _user(db, "Sneha Reddy", "sneha@demo.in", "demo123")

        if db.query(Item).count() > 0:
            return {"skipped": True, "reason": "items already present"}

        variant = 0
        created = []
        for i, p in enumerate(PAIRS):
            lost_i = _make_item(db, aarav if i % 2 == 0 else rohan, "lost", p["title_lost"], p["desc_lost"],
                                p["cat"], p["color"], p["brand"], p["loc_lost"], 2,
                                p["kind"], p["primary"], p["accent"], p["cracked"],
                                marks=p["marks"], contents=p["contents"], lock=p["lock"], variant=variant,
                                has_photo=p.get("has_photo_lost", True))
            variant += 1
            found_i = _make_item(db, priya if i % 2 == 0 else sneha, "found", p["title_found"], p["desc_found"],
                                 p["cat"], p["color"], p["brand"], p["loc_found"], 1,
                                 p["kind"], p["primary"], p["accent"], p["cracked"],
                                 marks=p["marks"], contents=p["contents"], lock=p["lock"], variant=variant)
            variant += 1
            created += [lost_i, found_i]

        for s in SINGLES:
            reporter = priya if s["typ"] == "found" else sneha
            created.append(_make_item(db, reporter, s["typ"], s["title"], s["desc"], s["cat"], s["color"],
                                      s["brand"], s["loc"], 1, s["kind"], s["primary"], s["accent"], False,
                                      marks=s["marks"], contents=s["contents"], variant=variant))
            variant += 1

        for item in created:
            if item.type == "found":
                persist_matches(db, item, notify=False)

        return {"created_items": len(created), "admin": admin.email}
    finally:
        if own_session:
            db.close()


if __name__ == "__main__":
    from .database import init_db

    init_db()
    print(run_seed())
    print("Logins -> admin: admin@findit.ai / admin123 | demo user: aarav@demo.in / demo123")
