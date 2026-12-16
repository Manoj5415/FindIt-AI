"""Unit tests for the pure matching/verification logic (no server needed).

Run:  .venv\\Scripts\\python tests\\test_matching.py     (or under pytest)
"""
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
os.environ.setdefault("FINDIT_EMBEDDING_MODE", "fallback")

from app.embeddings.fallback import cosine, text_vector, tokens  # noqa: E402
from app.matching import band, category_score, location_score, score_answer  # noqa: E402
from app.safety import detect_contact_info  # noqa: E402


def test_text_vector_similarity():
    a = text_vector("black leather wallet with white sticker")
    b = text_vector("dark bifold wallet has a round white sticker")
    c = text_vector("red umbrella found at metro station")
    assert cosine(a, b) > cosine(a, c), (cosine(a, b), cosine(a, c))


def test_tokens_drops_stopwords():
    assert "the" not in tokens("the black wallet") and "black" in tokens("the black wallet")


def test_category():
    assert category_score("Electronics", "Electronics") == 1.0
    assert category_score("Bags & Wallets", "Documents & Cards") == 0.0


def test_location():
    assert location_score("Central Library entrance", "Central Library entrance desk") > 0.6
    assert location_score("Hostel corridor", "Metro station") == 0.0
    # forgotten place must degrade gracefully, not zero out the match
    assert location_score("", "Metro station") == 0.3
    assert location_score("Metro station", "") == 0.3


def test_score_answer():
    priv = "Round white sticker with a gold star on the front flap"
    good = score_answer(priv, "round white sticker with gold star on front")
    bad = score_answer(priv, "I think it was brown and plain")
    assert good > 0.55 and bad < 0.3, (good, bad)
    assert band(good) == "matches" and band(bad) == "no match"


def test_safety_filter():
    assert detect_contact_info("Call me at +91 98765 43210")
    assert detect_contact_info("my email is test@gmail.com")
    assert detect_contact_info("pay on UPI name@okaxis please")
    assert detect_contact_info("message me on WhatsApp")
    assert detect_contact_info("reach me at 9812345678")  # bare Indian mobile
    assert detect_contact_info("Hi, I lost this wallet near the library entrance") is None
    assert detect_contact_info("I can come to the desk at 4 PM today") is None


if __name__ == "__main__":
    test_text_vector_similarity()
    test_tokens_drops_stopwords()
    test_category()
    test_location()
    test_score_answer()
    test_safety_filter()
    print("ALL UNIT TESTS PASSED")
