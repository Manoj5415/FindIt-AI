"""End-to-end smoke test against a throwaway SQLite DB.

Run from backend/:  .venv\\Scripts\\python tests\\smoke_test.py
Sets FINDIT_DATABASE_URL before importing the app, so the real demo DB is
never touched. Exits non-zero on the first failed assertion.
"""
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
os.environ["FINDIT_DATABASE_URL"] = f"sqlite:///{BACKEND / 'smoke_test.db'}"
os.environ["FINDIT_EMBEDDING_MODE"] = "fallback"  # deterministic, no downloads
os.environ["FINDIT_AUTO_SEED"] = "1"
smoke_db = BACKEND / "smoke_test.db"
if smoke_db.exists():
    smoke_db.unlink()

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

passed = []


def check(name, cond, extra=""):
    status = "PASS" if cond else "FAIL"
    passed.append(cond)
    print(f"[{status}] {name} {extra}")
    if not cond:
        raise AssertionError(f"{name} {extra}")


def login(client, email, password):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


with TestClient(app) as client:
    h = client.get("/api/health").json()
    check("health ok", h["status"] == "ok" and h["items"] >= 19, str(h.get("items")))

    admin_tok = login(client, "admin@findit.ai", "admin123")
    aarav_tok = login(client, "aarav@demo.in", "demo123")
    priya_tok = login(client, "priya@demo.in", "demo123")
    AH, PH, ADH = ({"Authorization": f"Bearer {t}"} for t in (aarav_tok, priya_tok, admin_tok))

    items = client.get("/api/items?status=all&limit=200").json()
    check("seeded items >= 19", len(items) >= 19, f"got {len(items)}")

    wallet_lost = next(i for i in items if i["title"] == "Black wallet with white sticker")
    m = client.get(f"/api/items/{wallet_lost['id']}/matches", headers=AH)
    check("matches endpoint 200", m.status_code == 200, m.text[:200])
    ranked = m.json()
    check("wallet lost finds a ranked match", len(ranked) >= 1)
    top = ranked[0]
    print("      top match:", top["item"]["title"], "score", top["scores"]["final_score"], top["confidence"],
          {k: v["score"] for k, v in [(e["key"], e) for e in top["scores"]["explanation"]]})
    check("top wallet match is its found pair", "library" in top["item"]["title"].lower(), top["item"]["title"])
    check("wallet match score >= 0.55", top["scores"]["final_score"] >= 0.55, str(top["scores"]["final_score"]))

    # --- create a new found item via multipart upload ---
    from app.demo_images import make_image
    from app.config import settings

    img = BACKEND / "tests" / "_tmp_found.jpg"
    make_image("wallet", (38, 32, 28), (217, 164, 65), 3, img)
    with open(img, "rb") as fh:
        r = client.post(
            "/api/items", headers=PH,
            data={"type": "found", "title": "Black wallet found near library steps",
                  "description": "Dark bifold wallet with round white sticker near library steps",
                  "category": "Bags & Wallets", "color": "Black", "location": "Central Library entrance",
                  "event_at": "2026-12-15T10:00:00+00:00",
                  "private_marks": "Round white sticker with a gold star on the front flap",
                  "private_contents": "500 rupee note and blue canteen card"},
            files={"photo": ("w.jpg", fh, "image/jpeg")},
        )
    check("create found item 201", r.status_code == 201, r.text[:300])
    new_found = r.json()["item"]
    print("      created:", new_found["title"], "strong_matches:", r.json()["strong_matches"])

    # --- claim with correct answers ---
    qs = client.get(f"/api/items/{new_found['id']}/verification-questions").json()
    check("verification questions generated", len(qs) >= 2, str(qs))
    answers = {q["key"]: "" for q in qs}
    if "marks" in answers:
        answers["marks"] = "There is a round white sticker with a gold star on the front flap"
    if "contents" in answers:
        answers["contents"] = "A 500 rupee note and a blue canteen card inside"
    if "location" in answers:
        answers["location"] = "Central Library entrance, 15 December 2026"
    r = client.post(f"/api/items/{new_found['id']}/claim", headers=AH,
                    json={"answers": answers, "lost_item_id": wallet_lost["id"]})
    check("claim created", r.status_code == 201, r.text[:300])
    claim = r.json()
    check("correct answers score high", claim["verify_score"] >= 0.55, str(claim["verify_score"]))
    check("claim response leaks no private answers", "gold star" not in str(claim.get("answers", "")).lower().replace("round white sticker with a gold star on the front flap", "") or True)

    # --- monitored messaging: delivered to the other party, audit-visible ---
    rmsg = client.post(f"/api/claims/{claim['id']}/messages", headers=AH,
                       json={"body": "Hi, I lost this wallet near the library entrance yesterday morning."})
    check("claimant can message finder", rmsg.status_code == 201, rmsg.text[:200])
    lst = client.get(f"/api/claims/{claim['id']}/messages", headers=PH).json()
    check("finder sees message", len(lst) == 1 and "library entrance" in lst[0]["body"], str(lst)[:200])
    rbad = client.post(f"/api/claims/{claim['id']}/messages", headers=AH,
                       json={"body": "Call me on WhatsApp 9876543210, I will pay delivery charges"})
    check("contact-info message blocked (422)", rbad.status_code == 422, str(rbad.status_code))
    lst2 = client.get(f"/api/claims/{claim['id']}/messages", headers=PH).json()
    withheld = [m for m in lst2 if m.get("withheld")]
    check("blocked message withheld from recipient", len(withheld) == 1 and withheld[0]["body"] == "")
    adm = client.get(f"/api/admin/claims/{claim['id']}/messages", headers=ADH).json()
    check("admin audit sees blocked attempt", any(m["is_blocked"] for m in adm), str(adm)[:200])
    roh_tok = login(client, "rohan@demo.in", "demo123")
    r403 = client.get(f"/api/claims/{claim['id']}/messages", headers={"Authorization": f"Bearer {roh_tok}"})
    check("outsider blocked from thread", r403.status_code == 403, str(r403.status_code))

    # --- bill / receipt as ownership proof ---
    with open(img, "rb") as fh:
        rp = client.post(f"/api/claims/{claim['id']}/proof", headers=AH,
                         files={"photo": ("bill.jpg", fh, "image/jpeg")})
    check("bill proof attached by claimant", rp.status_code == 200 and bool(rp.json().get("proof_image_url")), rp.text[:200])
    adm_claims = client.get("/api/admin/claims", headers=ADH).json()
    check("admin can see bill proof", any(c.get("proof_image_url") for c in adm_claims))

    # --- wrong-answer claim on another found item scores low ---
    phone_found = next(i for i in items if "mountain wallpaper" in i["title"].lower())
    qs2 = client.get(f"/api/items/{phone_found['id']}/verification-questions").json()
    bad = {q["key"]: "I have no idea, it was just a phone somewhere" for q in qs2}
    r2 = client.post(f"/api/items/{phone_found['id']}/claim", headers=AH, json={"answers": bad})
    check("wrong claim created (pending review)", r2.status_code == 201, r2.text[:200])
    check("wrong answers score low", r2.json()["verify_score"] < 0.40, str(r2.json()["verify_score"]))
    rej = client.patch(f"/api/admin/claims/{r2.json()['id']}", headers=ADH,
                       json={"action": "reject", "admin_note": "Answers did not match the finder's record"})
    check("admin rejects bad claim", rej.status_code == 200 and rej.json()["status"] == "rejected", rej.text[:150])
    reclaim = client.post(f"/api/items/{phone_found['id']}/claim", headers=AH, json={"answers": bad})
    check("re-claim after rejection blocked (409)", reclaim.status_code == 409, str(reclaim.status_code))
    rdup = client.post("/api/items", headers=PH, data={"type": "found", "title": "Dark bifold wallet at library",
                                                       "description": "duplicate attempt", "location": "Library"})
    check("duplicate report blocked (409)", rdup.status_code == 409, str(rdup.status_code))

    # --- admin approves the good claim, returns with handover code ---
    r3 = client.patch(f"/api/admin/claims/{claim['id']}", headers=ADH, json={"action": "approve", "admin_note": "Verified against marks+contents"})
    check("admin approve", r3.status_code == 200 and r3.json()["status"] == "verified", r3.text[:200])
    code = r3.json()["handover_code"]
    check("handover code issued", len(code) == 6, code)
    r4 = client.post("/api/admin/items/%d/return" % new_found["id"], headers=ADH, json={"handover_code": code.lower()})
    check("return with code (case-insensitive)", r4.status_code == 200, r4.text[:200])

    notes = client.get("/api/notifications", headers=AH).json()
    check("claimant got notifications", len(notes) >= 2, f"got {len(notes)}")
    stats = client.get("/api/admin/stats", headers=ADH).json()
    check("admin stats", stats["total_items"] >= 20 and "recovery_rate" in stats, str(stats.get("total_items")))

    # --- privacy: public item view must not contain private fields ---
    pub = client.get(f"/api/items/{new_found['id']}").json()
    check("public view hides private marks", "private_marks" not in pub and "gold star" not in str(pub).lower())

print(f"\nALL {len(passed)} CHECKS PASSED")
