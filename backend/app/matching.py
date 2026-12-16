"""Score fusion + ownership-verification scoring.

Final score = weighted sum of independent, human-explainable signals:

    image    0.38   cosine(CLIP or classical image vectors)
    text     0.32   cosine(MiniLM or hashing-TF text vectors)
    location 0.10   token containment of place names
    date     0.07   exp decay over days between lost/found
    category 0.08   exact / same-family / different
    colour   0.05   colour-word overlap

Every component is stored on the Match row and returned to the UI, so a user
(and an examiner) can always answer "WHY did it rank this high?" — matches are
ranked suggestions, never automatic decisions, and a human confirms ownership.
"""
import logging
import math
from difflib import SequenceMatcher

from sqlalchemy.orm import Session

from . import embeddings
from .config import settings
from .embeddings.fallback import cosine, tokens
from .models import Item, Match

log = logging.getLogger("findit.matching")

WEIGHTS = {"image": 0.38, "text": 0.32, "category": 0.08, "location": 0.10, "date": 0.07, "color": 0.05}

CATEGORY_FAMILIES = [
    {"electronics", "phone", "mobile", "smartphone", "laptop", "tablet", "headphones", "earbuds", "charger", "watch"},
    {"bags", "bag", "backpack", "school bag", "laptop bag", "wallet", "purse"},
    {"documents", "id card", "documents & cards", "card", "passport", "certificate"},
    {"accessories", "sunglasses", "umbrella", "keys", "accessory", "bottle", "water bottle"},
    {"books & stationery", "book", "notebook", "stationery"},
    {"clothing", "clothes", "jacket", "cap"},
]


def item_text(item: Item) -> str:
    return " ".join([item.title or "", item.description or "", item.category or "", item.color or "", item.brand or ""])


def ensure_embeddings(item: Item) -> None:
    """Re-embed a row if it was produced by a different model than the active one."""
    if item.image_path and item.image_model != embeddings.image_tag():
        path = settings.upload_dir / item.image_path
        if path.exists():
            item.image_embedding, item.image_model = embeddings.embed_image(path)
    if item.text_model != embeddings.text_tag():
        item.text_embedding, item.text_model = embeddings.embed_text(item_text(item))


def _family(category: str) -> int:
    c = (category or "").lower()
    for i, group in enumerate(CATEGORY_FAMILIES):
        if c in group or any(g in c for g in group):
            return i
    return -1


def category_score(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    if a.lower() == b.lower():
        return 1.0
    fa, fb = _family(a), _family(b)
    return 0.5 if fa >= 0 and fa == fb else 0.0


COLOURS = {
    "black", "white", "red", "blue", "green", "brown", "silver", "gold", "grey", "gray",
    "pink", "purple", "yellow", "orange", "maroon", "navy", "beige", "transparent",
}


def colour_words(item: Item) -> set[str]:
    words = set(tokens(item.color or "")) | (set(tokens(item.description or "")) & COLOURS)
    words |= set(tokens(item.title or "")) & COLOURS
    grey = words & {"grey", "gray"}
    if grey:
        words.discard("gray")
        words.add("grey")
    return words


def _field_colours(item: Item) -> set[str]:
    words = set(tokens(item.color or "")) & COLOURS
    if "grey" in words or "gray" in words:
        words.discard("gray")
        words.add("grey")
    return words


def colour_score_real(a: Item, b: Item) -> float:
    """Primary colour = explicit colour field. Description colours (e.g. a
    white sticker on a black wallet) are only a fallback when a field is
    missing, otherwise they create false overlaps between unrelated items."""
    fa, fb = _field_colours(a), _field_colours(b)
    if fa and fb:
        return 1.0 if fa & fb else 0.0
    ca, cb = colour_words(a), colour_words(b)
    if not ca or not cb:
        return 0.5  # unknown colour on one side: neutral
    return 1.0 if ca & cb else 0.0


def location_score(a: str, b: str) -> float:
    ta, tb = set(tokens(a or "")), set(tokens(b or ""))
    if not ta or not tb:
        return 0.3
    inter = len(ta & tb)
    if inter == 0:
        return 0.0
    return inter / min(len(ta), len(tb))


def date_score(a, b) -> float:
    if a is None or b is None:
        return 0.4
    days = abs((a - b).total_seconds()) / 86400.0
    return math.exp(-days / 7.0)


def compute_scores(lost: Item, found: Item) -> dict:
    img = cosine(lost.image_embedding, found.image_embedding) if lost.image_embedding and found.image_embedding else None
    txt = cosine(lost.text_embedding, found.text_embedding)
    cat = category_score(lost.category, found.category)
    loc = location_score(lost.location, found.location)
    dat = date_score(lost.event_at, found.event_at)
    col = colour_score_real(lost, found)

    weights = dict(WEIGHTS)
    parts = {"text": txt, "category": cat, "location": loc, "date": dat, "color": col}
    if img is None:  # one side has no photo: renormalise instead of punishing
        weights.pop("image")
    else:
        parts["image"] = img
    total_w = sum(weights.values())
    final = sum(parts[k] * weights[k] for k in parts) / total_w

    def pct(x):
        return None if x is None else round(float(x), 4)

    return {
        "image_score": pct(img),
        "text_score": pct(txt),
        "category_score": pct(cat),
        "location_score": pct(loc),
        "date_score": pct(dat),
        "color_score": pct(col),
        "final_score": round(float(final), 4),
        "explanation": _explain(parts),
    }


def _explain(parts: dict) -> list[dict]:
    labels = {
        "image": "Photo similarity",
        "text": "Description similarity",
        "category": "Same category",
        "location": "Same/nearby place",
        "date": "Close in time",
        "color": "Colour match",
    }
    notes = {
        "image": "Visual features of the two photos compared.",
        "text": "Wording of the two descriptions compared semantically.",
        "category": "Both reports use the same item category.",
        "location": "Place names overlap between the reports.",
        "date": "Lost and found dates are close together.",
        "color": "Both reports mention the same colour.",
    }
    out = []
    for key in ("image", "text", "location", "date", "category", "color"):
        if key in parts and parts[key] is not None:
            out.append({"key": key, "label": labels[key], "score": round(float(parts[key]), 3), "note": notes[key]})
    return out


def confidence_label(final: float) -> str:
    if final >= 0.80:
        return "Very high"
    if final >= 0.65:
        return "High"
    if final >= settings.match_threshold:
        return "Possible match"
    if final >= 0.35:
        return "Weak"
    return "Unlikely"


def rank_candidates(db: Session, item: Item, limit: int = 20) -> list[tuple[Item, dict]]:
    ensure_embeddings(item)
    opposite = "found" if item.type == "lost" else "lost"
    candidates = (
        db.query(Item)
        .filter(Item.type == opposite, Item.status == "open", Item.id != item.id, Item.reporter_id != item.reporter_id)
        .all()
    )
    scored = []
    for cand in candidates:
        ensure_embeddings(cand)
        scores = compute_scores(item, cand) if item.type == "lost" else compute_scores(cand, item)
        scored.append((cand, scores))
    db.commit()  # persist any model-upgrade re-embeddings so they are computed once, not per request
    scored.sort(key=lambda pair: pair[1]["final_score"], reverse=True)
    return scored[:limit]


def persist_matches(db: Session, item: Item, notify: bool = True) -> list[Match]:
    """Upsert Match rows for an item and notify both parties past the threshold."""
    from .notifications import create_notification

    ranked = rank_candidates(db, item, limit=50)
    saved: list[Match] = []
    for cand, scores in ranked:
        lost, found = (item, cand) if item.type == "lost" else (cand, item)
        row = (
            db.query(Match).filter(Match.lost_id == lost.id, Match.found_id == found.id).first()
        )
        if row is None:
            row = Match(lost_id=lost.id, found_id=found.id)
            db.add(row)
        for field in ("image_score", "text_score", "category_score", "location_score", "date_score", "color_score", "final_score"):
            setattr(row, field, scores[field] if scores[field] is not None else 0.0)
        row.explanation = scores["explanation"]
        saved.append(row)
        if notify and scores["final_score"] >= settings.match_threshold and not row.notified:
            pct = int(scores["final_score"] * 100)
            create_notification(
                db, lost.reporter_id, f"Possible match found ({pct}%)",
                f"A found item may be yours: “{found.title}”. Open FindIt AI to review the match.",
                kind="match", item_id=lost.id,
            )
            create_notification(
                db, found.reporter_id, f"Possible owner found ({pct}%)",
                f"Someone lost an item that may match yours: “{lost.title}”. Open FindIt AI to review.",
                kind="match", item_id=found.id,
            )
            row.notified = True
            log.info("notify match lost=%s found=%s score=%.3f", lost.id, found.id, scores["final_score"])
    db.commit()
    for row in saved:
        db.refresh(row)
    return saved


# --------------------------------------------------------------------------
# Ownership verification
# --------------------------------------------------------------------------

def verification_questions(item: Item) -> list[dict]:
    """Canonical question set for a FOUND item (includes private answers)."""
    questions = []
    if item.private_marks:
        questions.append({
            "key": "marks",
            "question": "Describe any unique mark, sticker, scratch, label or brand detail on the item.",
            "private": item.private_marks, "weight": 0.40,
        })
    if item.private_contents:
        questions.append({
            "key": "contents",
            "question": "What was inside, attached to, or kept with the item?",
            "private": item.private_contents, "weight": 0.30,
        })
    if item.lockscreen_detail:
        questions.append({
            "key": "lockscreen",
            "question": "What does the lock screen, wallpaper or home screen show?",
            "private": item.lockscreen_detail, "weight": 0.20,
        })
    questions.append({
        "key": "location",
        "question": "Where exactly was the item, and when did you lose it?",
        "private": f"{item.location} {item.event_at.date().isoformat() if item.event_at else ''} {item.precise_note or ''}",
        "weight": 0.10,
    })
    return questions


def score_answer(private_text: str, answer: str) -> float:
    """Fuzzy answer check: token containment blended with string similarity."""
    priv_tokens = set(tokens(private_text))
    ans_tokens = set(tokens(answer or ""))
    if not priv_tokens or not ans_tokens:
        return 0.0
    containment = len(priv_tokens & ans_tokens) / min(len(priv_tokens), len(ans_tokens))
    ratio = SequenceMatcher(None, " ".join(sorted(priv_tokens)), " ".join(sorted(ans_tokens))).ratio()
    return round(min(1.0, max(containment, ratio * 0.85)), 4)


def band(score: float) -> str:
    if score >= 0.55:
        return "matches"
    if score >= 0.30:
        return "partial"
    return "no match"
