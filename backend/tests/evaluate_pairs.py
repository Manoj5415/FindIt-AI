"""Evaluation: for every seeded LOST item, is its true FOUND pair ranked #1?

Prints a table viva/reports can quote. Uses the matching engine read-only.
Run from backend/:  .venv\\Scripts\\python tests\\evaluate_pairs.py
"""
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.database import SessionLocal  # noqa: E402
from app.matching import rank_candidates  # noqa: E402
from app.models import Item  # noqa: E402

# True pairs by title (seed.py PAIRS order)
PAIRS = [
    ("Black wallet with white sticker", "Dark bifold wallet at library"),
    ("Blue phone lost in hostel corridor", "Phone with mountain wallpaper"),
    ("Red backpack missing from canteen", "Reddish school bag near canteen counter"),
    ("Blue steel bottle lost somewhere in college", "Blue steel water bottle found in class"),
    ("Black umbrella lost near admin block", "Black umbrella at admin office"),
    ("Student ID card missing", "Student ID card found at admin office"),
    ("White earbuds case lost in CS Lab 3", "White earbuds case found in lab"),
    ("Brown sunglasses lost at cafeteria", "Sunglasses found at cafeteria table"),
]


def main():
    db = SessionLocal()
    top1 = 0
    print(f"{'Lost item':44s} {'true pair rank':>14s} {'top score':>9s}  engine top-1")
    for lost_title, found_title in PAIRS:
        lost = db.query(Item).filter(Item.title == lost_title).first()
        if lost is None:
            print(f"{lost_title:44s}  MISSING IN DB")
            continue
        ranked = rank_candidates(db, lost, limit=10)
        titles = [c.title for c, _ in ranked]
        rank = titles.index(found_title) + 1 if found_title in titles else -1
        if rank == 1:
            top1 += 1
        print(f"{lost_title:44s} {rank:>14d} {ranked[0][1]['final_score']:>9.3f}  {ranked[0][0].title}")
    print(f"\nTop-1 accuracy on seeded pairs: {top1}/{len(PAIRS)} = {top1 / len(PAIRS):.0%}")
    print(f"Embedding mode env: {os.getenv('FINDIT_EMBEDDING_MODE', 'auto')}")


if __name__ == "__main__":
    main()
