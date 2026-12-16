"""Programmatic demo photos for the seed data.

Each lost/found pair is drawn from the same object recipe with a different
background, slight rotation and scale — visually the same item photographed
in two places, which is exactly the matching problem. No stock photos, no
hotlinking, works fully offline. Re-run anytime: python -m app.seed
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def _font(size=34):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _rr(draw, box, radius, **kw):
    draw.rounded_rectangle(box, radius=radius, **kw)


def draw_wallet(d, cx, cy, s, body, accent):
    w, h = 340 * s, 220 * s
    _rr(d, [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 24 * s, fill=body, outline=(20, 16, 12), width=max(2, int(5 * s)))
    d.rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy - h / 2 + 52 * s], fill=tuple(max(0, c - 35) for c in body))
    for i in range(3):
        y = cy + (10 + i * 38) * s
        d.line([cx - w / 2 + 26 * s, y, cx + w / 2 - 26 * s, y], fill=(240, 230, 210), width=max(2, int(6 * s)))
    # round white sticker with star (the distinguishing mark)
    sx, sy, r = cx + 95 * s, cy - 58 * s, 34 * s
    d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(250, 250, 246), outline=(150, 140, 120), width=max(2, int(3 * s)))
    d.polygon([
        (sx, sy - 20 * s), (sx + 6 * s, sy - 6 * s), (sx + 20 * s, sy - 5 * s), (sx + 9 * s, sy + 3 * s),
        (sx + 13 * s, sy + 17 * s), (sx, sy + 9 * s), (sx - 13 * s, sy + 17 * s), (sx - 9 * s, sy + 3 * s),
        (sx - 20 * s, sy - 5 * s), (sx - 6 * s, sy - 6 * s),
    ], fill=accent)


def draw_phone(d, cx, cy, s, body, accent, cracked=False):
    w, h = 210 * s, 420 * s
    _rr(d, [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 36 * s, fill=(18, 18, 22), outline=(60, 60, 66), width=max(2, int(4 * s)))
    inner = [cx - w / 2 + 12 * s, cy - h / 2 + 12 * s, cx + w / 2 - 12 * s, cy + h / 2 - 12 * s]
    _rr(d, inner, 28 * s, fill=body)
    # mountain wallpaper: two triangles + sun
    x0, y0, x1, y1 = inner
    d.ellipse([x1 - 90 * s, y0 + 60 * s, x1 - 46 * s, y0 + 104 * s], fill=(255, 220, 120))
    d.polygon([(x0 + 16 * s, y1 - 26 * s), (x0 + 92 * s, y0 + 190 * s), (x0 + 168 * s, y1 - 26 * s)], fill=accent)
    d.polygon([(x0 + 70 * s, y1 - 26 * s), (x0 + 150 * s, y0 + 230 * s), (x1 - 16 * s, y1 - 26 * s)], fill=tuple(max(0, c - 45) for c in accent))
    d.text((cx - 52 * s, cy - 150 * s), "9:41", fill=(255, 255, 255), font=_font(int(44 * s)))
    d.ellipse([cx - 8 * s, y0 + 22 * s, cx + 8 * s, y0 + 38 * s], fill=(10, 10, 12))
    if cracked:
        x, y = x1 - 26 * s, y1 - 30 * s
        for dx, dy in [(-46, -40), (-20, -58), (-58, -8), (-8, -26)]:
            d.line([x, y, x + dx * s, y + dy * s], fill=(255, 255, 255), width=max(1, int(2 * s)))


def draw_backpack(d, cx, cy, s, body, accent):
    w, h = 280 * s, 340 * s
    _rr(d, [cx - w / 2, cy - h / 2 + 40 * s, cx + w / 2, cy + h / 2], 60 * s, fill=body, outline=(25, 20, 18), width=max(2, int(5 * s)))
    d.arc([cx - 60 * s, cy - h / 2 - 20 * s, cx + 60 * s, cy - h / 2 + 80 * s], 180, 360, fill=accent, width=max(3, int(12 * s)))
    _rr(d, [cx - 105 * s, cy + 30 * s, cx + 105 * s, cy + h / 2 - 30 * s], 30 * s, outline=accent, width=max(2, int(6 * s)))
    d.line([cx - w / 2 + 30 * s, cy - 30 * s, cx + w / 2 - 30 * s, cy - 30 * s], fill=accent, width=max(2, int(8 * s)))
    # side bottle pocket + bottle
    _rr(d, [cx + w / 2 - 18 * s, cy - 10 * s, cx + w / 2 + 52 * s, cy + 120 * s], 14 * s, fill=tuple(max(0, c - 40) for c in body))
    _rr(d, [cx + w / 2 + 4 * s, cy - 70 * s, cx + w / 2 + 34 * s, cy + 40 * s], 12 * s, fill=(70, 150, 220))
    for sx in (-1, 1):
        _rr(d, [cx + sx * (w / 2 + 6 * s) - 22 * s, cy - h / 2 + 70 * s, cx + sx * (w / 2 + 6 * s) + 22 * s, cy + 20 * s], 18 * s, fill=accent)


def draw_bottle(d, cx, cy, s, body, accent):
    w = 150 * s
    _rr(d, [cx - w / 2, cy - 130 * s, cx + w / 2, cy + 200 * s], 40 * s, fill=body, outline=(30, 30, 30), width=max(2, int(4 * s)))
    d.rectangle([cx - 34 * s, cy - 190 * s, cx + 34 * s, cy - 128 * s], fill=accent)
    d.rectangle([cx - 40 * s, cy - 202 * s, cx + 40 * s, cy - 186 * s], fill=tuple(max(0, c - 50) for c in accent))
    d.rectangle([cx - w / 2, cy + 30 * s, cx + w / 2, cy + 120 * s], fill=(245, 245, 240))
    d.text((cx - 52 * s, cy + 58 * s), "STEEL", fill=accent, font=_font(int(30 * s)))
    d.line([cx - 26 * s, cy - 120 * s, cx - 26 * s, cy + 180 * s], fill=(255, 255, 255), width=max(2, int(10 * s)))


def draw_umbrella(d, cx, cy, s, body, accent):
    cx0, top = cx, cy - 150 * s
    for i in range(6):
        x0 = cx0 - 230 * s + i * (460 * s / 6)
        x1 = x0 + (460 * s / 6)
        col = body if i % 2 == 0 else tuple(max(0, c - 45) for c in body)
        d.pieslice([cx0 - 230 * s, top, cx0 + 230 * s, top + 330 * s], 180 + i * 30, 210 + i * 30, fill=col, outline=(20, 20, 20), width=2)
        d.line([cx0, top + 165 * s, (x0 + x1) / 2, top + 165 * s], fill=(20, 20, 20), width=2)
    d.line([cx0, top + 10 * s, cx0, cy + 230 * s], fill=(40, 40, 40), width=max(2, int(7 * s)))
    d.arc([cx0 - 44 * s, cy + 196 * s, cx0 + 10 * s, cy + 280 * s], 270, 90, fill=accent, width=max(2, int(8 * s)))
    d.polygon([(cx0, top - 34 * s), (cx0 + 10 * s, top), (cx0 - 10 * s, top)], fill=accent)


def draw_idcard(d, cx, cy, s, body, accent):
    w, h = 380 * s, 240 * s
    _rr(d, [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 18 * s, fill=body, outline=(40, 40, 40), width=max(2, int(4 * s)))
    d.rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy - h / 2 + 46 * s], fill=accent)
    d.text((cx - w / 2 + 18 * s, cy - h / 2 + 10 * s), "STUDENT ID", fill=(255, 255, 255), font=_font(int(26 * s)))
    _rr(d, [cx - w / 2 + 22 * s, cy - 22 * s, cx - w / 2 + 112 * s, cy + 82 * s], 10 * s, fill=(210, 220, 235))
    d.ellipse([cx - w / 2 + 52 * s, cy - 6 * s, cx - w / 2 + 82 * s, cy + 24 * s], fill=accent)
    for i, ln in enumerate([120, 170, 140]):
        y = cy - 8 * s + i * 34 * s
        d.line([cx - w / 2 + 134 * s, y, cx - w / 2 + 134 * s + ln * s, y], fill=(90, 90, 100), width=max(2, int(7 * s)))


def draw_earbuds(d, cx, cy, s, body, accent):
    _rr(d, [cx - 150 * s, cy - 60 * s, cx + 110 * s, cy + 140 * s], 54 * s, fill=body, outline=(150, 150, 155), width=max(2, int(4 * s)))
    d.line([cx - 150 * s, cy - 18 * s, cx + 110 * s, cy - 18 * s], fill=(190, 190, 195), width=max(2, int(5 * s)))
    d.ellipse([cx - 32 * s, cy + 34 * s, cx - 14 * s, cy + 52 * s], fill=(70, 220, 150))
    for dx, dy in [(165, -30), (205, 60)]:
        bx, by = cx + dx * s, cy + dy * s
        d.ellipse([bx - 34 * s, by - 34 * s, bx + 34 * s, by + 34 * s], fill=body, outline=accent, width=max(2, int(4 * s)))
        d.line([bx + 8 * s, by + 22 * s, bx + 26 * s, by + 84 * s], fill=body, width=max(3, int(22 * s)))


def draw_sunglasses(d, cx, cy, s, body, accent):
    for sgn in (-1, 1):
        bx = cx + sgn * 105 * s
        _rr(d, [bx - 92 * s, cy - 62 * s, bx + 92 * s, cy + 62 * s], 42 * s, fill=body, outline=accent, width=max(2, int(7 * s)))
        d.line([bx - 60 * s, cy + 34 * s, bx - 10 * s, cy - 40 * s], fill=(255, 255, 255), width=max(2, int(12 * s)))
    d.line([cx - 16 * s, cy - 18 * s, cx + 16 * s, cy - 18 * s], fill=accent, width=max(2, int(10 * s)))
    d.line([cx - 196 * s, cy - 40 * s, cx - 256 * s, cy - 90 * s], fill=accent, width=max(2, int(9 * s)))
    d.line([cx + 196 * s, cy - 40 * s, cx + 256 * s, cy - 90 * s], fill=accent, width=max(2, int(9 * s)))


def draw_keys(d, cx, cy, s, body, accent):
    d.ellipse([cx - 120 * s, cy - 150 * s, cx + 20 * s, cy - 10 * s], outline=accent, width=max(3, int(12 * s)))
    for dx, dy, rot in [(0, 0, 0), (90, 70, 1)]:
        kx, ky = cx + dx * s, cy + dy * s
        d.rectangle([kx - 16 * s, ky, kx + 16 * s, ky + 170 * s], fill=body, outline=(60, 60, 60), width=2)
        for i, ty in enumerate([110, 140]):
            d.rectangle([kx + 16 * s, ky + ty * s, kx + (44 if i == 0 else 34) * s, ky + (ty + 22) * s], fill=body)
        d.ellipse([kx - 9 * s, ky + 8 * s, kx + 9 * s, ky + 26 * s], fill=(245, 243, 238))
    d.text((cx - 150 * s, cy + 210 * s), "KEYS", fill=accent, font=_font(int(28 * s)))


def draw_notebook(d, cx, cy, s, body, accent):
    w, h = 260 * s, 350 * s
    _rr(d, [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 14 * s, fill=body, outline=(50, 50, 55), width=max(2, int(4 * s)))
    d.rectangle([cx - w / 2, cy - h / 2, cx - w / 2 + 36 * s, cy + h / 2], fill=accent)
    for i in range(7):
        y = cy - 60 * s + i * 36 * s
        d.line([cx - w / 2 + 58 * s, y, cx + w / 2 - 26 * s, y], fill=(190, 200, 215), width=max(1, int(3 * s)))
    d.text((cx - w / 2 + 58 * s, cy - h / 2 + 22 * s), "ENG NOTES", fill=(255, 255, 255), font=_font(int(26 * s)))


DRAWERS = {
    "wallet": draw_wallet, "phone": draw_phone, "backpack": draw_backpack, "bottle": draw_bottle,
    "umbrella": draw_umbrella, "idcard": draw_idcard, "earbuds": draw_earbuds,
    "sunglasses": draw_sunglasses, "keys": draw_keys, "notebook": draw_notebook,
}

BACKGROUNDS = [(232, 234, 240), (214, 196, 168), (198, 214, 205), (224, 200, 205), (205, 216, 228)]


def make_image(kind: str, primary: tuple, accent: tuple, variant: int, out_path: Path, cracked: bool = False):
    bg = BACKGROUNDS[variant % len(BACKGROUNDS)]
    img = Image.new("RGB", (800, 600), bg)
    d = ImageDraw.Draw(img)
    # desk/context hint: a soft band at the bottom, different per variant
    d.rectangle([0, 480, 800, 600], fill=tuple(max(0, c - 28) for c in bg))
    s = 0.92 + (variant % 3) * 0.07
    cx, cy = 400 + ((variant * 37) % 81) - 40, 300 + ((variant * 53) % 61) - 30
    fn = DRAWERS[kind]
    if kind == "phone":
        fn(d, cx, cy, s, primary, accent, cracked=cracked)
    else:
        fn(d, cx, cy, s, primary, accent)
    img = img.rotate((variant % 5 - 2) * 4, resample=Image.BICUBIC, fillcolor=bg)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "JPEG", quality=88)
    return out_path
