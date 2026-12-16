"""Download REAL object photos for the seed data (Openverse primary, Wikimedia Commons fallback).

Each slot (e.g. wallet_lost) gets a real photograph of that kind of object —
two different photos per pair, like a real lost/found case. Source, title and
licence for every file land in seed_photos/CREDITS.md.

Run from backend/:  .venv\\Scripts\\python fetch_real_photos.py [--only a,b] [--pick slot:idx,...] [--list slot] [--force]
"""
import json
import re
import sys
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps

OUT = Path(__file__).resolve().parent / "seed_photos"
OUT.mkdir(exist_ok=True)
UA = {"User-Agent": "FindItAI-seed/1.0 (college mini project)"}

SLOTS = {
    "wallet_lost": "black leather wallet",
    "wallet_found": "leather wallet",
    "phone_lost": "blue smartphone",
    "phone_found": "black smartphone",
    "backpack_lost": "red backpack",
    "backpack_found": "school backpack",
    "bottle_lost": "blue water bottle",
    "bottle_found": "steel water bottle",
    "umbrella_lost": "black umbrella",
    "umbrella_found": "umbrella rain",
    "idcard_lost": "identification card",
    "idcard_found": "student id card",
    "earbuds_lost": "wireless earbuds case",
    "earbuds_found": "earbuds",
    "sunglasses_lost": "sunglasses",
    "sunglasses_found": "brown sunglasses",
    "umbrella_red_found": "red umbrella",
    "keys_lost": "keychain keys",
    "notebook_found": "notebook",
}
# Prefer clean object shots over people wearing/holding the thing.
PENALTY_WORDS = ["portrait", "woman", "man ", "wearing", "person", "face", "selfie", "girl", "boy", "holding", "hand holding"]
BAD_WORDS = ["map", "diagram", "logo", "poster", "screenshot", "icon", "stamp", "coin", "flag of"]


def _get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def openverse_candidates(term: str) -> list[dict]:
    params = {"q": term, "license_type": "all", "size": "large", "page_size": 20,
              "fields": "title,url,width,height,license,foreign_landing_url"}
    url = "https://api.openverse.org/v1/images/?" + urllib.parse.urlencode(params)
    data = _get_json(url)
    out = []
    for r in data.get("results", []):
        title = re.sub(r"<[^>]+>", "", r.get("title") or "untitled").strip()
        low = title.lower()
        if any(w in low for w in BAD_WORDS):
            continue
        if (r.get("width") or 0) < 600 and (r.get("height") or 0) < 600:
            continue
        penalty = sum(1 for w in PENALTY_WORDS if w in low)
        out.append({"title": title, "url": r.get("url"), "page": r.get("foreign_landing_url"),
                    "license": (r.get("license") or "?").upper(), "source": "Openverse", "penalty": penalty})
    out.sort(key=lambda c: c["penalty"])
    return out


def commons_candidates(term: str) -> list[dict]:
    params = {"action": "query", "format": "json", "generator": "search",
              "gsrsearch": f"{term} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 20,
              "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 900}
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    data = _get_json(url)
    pages = (data.get("query") or {}).get("pages") or {}
    out = []
    for page in pages.values():
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        ii = infos[0]
        title = page.get("title", "")
        if any(w in title.lower() for w in BAD_WORDS):
            continue
        if ii.get("width", 0) < 400 and ii.get("height", 0) < 400:
            continue
        out.append({"title": title, "url": ii.get("thumburl"), "page": ii.get("descriptionurl"),
                    "license": ((ii.get("extmetadata") or {}).get("LicenseShortName") or {}).get("value", "?"),
                    "source": "Wikimedia Commons", "penalty": 5})
    return out


def candidates(term: str) -> list[dict]:
    combined = []
    try:
        combined += openverse_candidates(term)
    except Exception as exc:
        print(f"  (openverse failed: {exc})")
    try:
        combined += commons_candidates(term)
    except Exception as exc:
        print(f"  (commons failed: {exc})")
    return combined


def download(url: str) -> Image.Image:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as resp:
        raw = resp.read()
    img = ImageOps.exif_transpose(Image.open(BytesIO(raw))).convert("RGB")
    if img.width < 350 or img.height < 250:
        raise ValueError("too small")
    img.thumbnail((1200, 1200))
    return img


def fetch_slot(slot: str, term: str, pick: int | None = None) -> dict | None:
    cands = candidates(term)
    if pick is not None:
        cands = [cands[pick]] if 0 <= pick < len(cands) else []
    for cand in cands[:14]:
        try:
            img = download(cand["url"])
        except Exception as exc:
            print(f"  {slot}: skip {cand['title'][:55]} ({str(exc)[:60]})")
            continue
        img.save(OUT / f"{slot}.jpg", "JPEG", quality=88)
        print(f"  {slot}: OK {img.size} [{cand['source']}/{cand['license']}] {cand['title'][:65]}")
        return {**cand, "slot": slot}
    print(f"  {slot}: FAILED — no usable photo for '{term}'")
    return None


def main():
    if "--list" in sys.argv:
        slot = sys.argv[sys.argv.index("--list") + 1]
        for i, cand in enumerate(candidates(SLOTS[slot])):
            if i >= 15:
                break
            print(f"{i}: [{cand['source']}/{cand['license']}] {cand['title']}")
        return
    picks = {}
    if "--pick" in sys.argv:
        for pair in sys.argv[sys.argv.index("--pick") + 1].split(","):
            s, idx = pair.rsplit(":", 1)
            picks[s] = int(idx)
    only = set(picks) if picks else None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))
    force = "--force" in sys.argv

    credits = []
    for slot, term in SLOTS.items():
        dest = OUT / f"{slot}.jpg"
        if only is None and dest.exists() and not force:
            print(f"  {slot}: exists, skipping")
            continue
        if only is not None and slot not in only:
            continue
        info = fetch_slot(slot, term, pick=picks.get(slot))
        if info:
            credits.append(info)
    if credits:
        lines = ["# Seed photo credits\n",
                 "Real photographs used for demo seed data, fetched via Openverse / Wikimedia Commons. "
                 "Verify each licence at the source before any reuse.\n"]
        for c in credits:
            lines.append(f"- **{c['slot']}** — [{c['title']}]({c['page']}) · {c['source']} · Licence: {c['license']}")
        (OUT / "CREDITS.md").write_text("\n".join(lines), encoding="utf-8")
        print(f"\nWrote {OUT / 'CREDITS.md'} ({len(credits)} credits)")
    have = sorted(p.stem for p in OUT.glob("*.jpg"))
    print(f"Slots on disk ({len(have)}/19): {have}")


if __name__ == "__main__":
    main()
