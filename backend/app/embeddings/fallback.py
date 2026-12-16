"""Dependency-free classical features (the always-works fallback).

Image vector = [HSV colour histogram | average-hash bits | Sobel edge-direction
histogram | per-channel mean/std]. This captures exactly what a human uses in a
lost-and-found desk: "same colour, same shape, same object".

Text vector = signed hashing vector over word uni+bigrams (a TF-style sketch
of a TF-IDF vector). Common words appear in many vectors and naturally wash
out under cosine similarity at matching time; production mode swaps this for
MiniLM sentence embeddings without touching the matching code.

Everything is plain numpy + Pillow so the demo runs in ~30 seconds of installs.
"""
import hashlib
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

TEXT_DIM = 1024
STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "at", "with", "was", "were",
    "is", "it", "this", "that", "i", "my", "me", "found", "lost", "near", "please", "help",
}


def tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", (text or "").lower()) if t not in STOPWORDS and len(t) > 1]


def _l2(v: np.ndarray) -> np.ndarray:
    norm = float(np.linalg.norm(v))
    return v / norm if norm > 1e-12 else v


def image_vector(image_path: str | Path) -> list[float]:
    img = Image.open(image_path)
    img = ImageOps.exif_transpose(img).convert("RGB")
    small = img.resize((96, 96))
    arr = np.asarray(small).astype(np.float64) / 255.0  # 96x96x3

    # --- HSV colour histogram (8 H x 4 S x 4 V = 128) ---
    hsv = np.asarray(small.convert("HSV")).astype(np.float64)
    h = (hsv[:, :, 0] / 255.0 * 8).astype(int).clip(0, 7)
    s = (hsv[:, :, 1] / 255.0 * 4).astype(int).clip(0, 3)
    v = (hsv[:, :, 2] / 255.0 * 4).astype(int).clip(0, 3)
    hist = np.zeros(128)
    idx = (h * 16 + s * 4 + v).ravel()
    np.add.at(hist, idx, 1.0)
    hist = hist / max(hist.sum(), 1.0)

    # --- average hash (8x8 luminance, centred) ---
    gray = arr.mean(axis=2)
    tiny = np.asarray(small.convert("L").resize((8, 8))).astype(np.float64) / 255.0
    ahash = (tiny - tiny.mean()).ravel()

    # --- Sobel edge direction histogram (8 bins) ---
    gx = np.zeros_like(gray)
    gy = np.zeros_like(gray)
    gx[:, 1:-1] = gray[:, 2:] - gray[:, :-2]
    gy[1:-1, :] = gray[2:, :] - gray[:-2, :]
    mag = np.sqrt(gx * gx + gy * gy)
    ang = (np.arctan2(gy, gx) + math.pi) / (2 * math.pi) * 8
    bins = np.zeros(8)
    np.add.at(bins, ang.astype(int).clip(0, 7).ravel(), mag.ravel())
    bins = bins / (bins.sum() + 1e-9)

    channel_stats = np.array(
        [arr[:, :, c].mean() for c in range(3)] + [arr[:, :, c].std() for c in range(3)]
    )
    vec = np.concatenate([hist * 2.0, ahash * 0.6, bins * 1.5, channel_stats])
    return [round(float(x), 6) for x in _l2(vec)]


def text_vector(text: str) -> list[float]:
    toks = tokens(text)
    grams = toks + [f"{a}_{b}" for a, b in zip(toks, toks[1:])]
    vec = np.zeros(TEXT_DIM)
    counts: dict[str, int] = {}
    for g in grams:
        counts[g] = counts.get(g, 0) + 1
    for gram, count in counts.items():
        digest = int(hashlib.md5(gram.encode()).hexdigest()[:8], 16)
        dim = digest % TEXT_DIM
        sign = 1.0 if (digest >> 8) % 2 == 0 else -1.0
        vec[dim] += sign * (1.0 + math.log(count))
    return [round(float(x), 6) for x in _l2(vec)]


def cosine(a, b) -> float:
    if not a or not b:
        return 0.0
    va, vb = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    if va.shape != vb.shape:
        return 0.0
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom < 1e-12:
        return 0.0
    return float(np.dot(va, vb) / denom)
