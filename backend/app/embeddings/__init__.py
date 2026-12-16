"""Provider facade.

One interface, two engines:
  * image: CLIP ViT-B/32 (512-d) when available, else classical features
  * text : MiniLM sentence embeddings (384-d) when available, else hashing TF

`FINDIT_EMBEDDING_MODE=fallback` forces the classical path (useful in a viva
with no internet). Every stored vector carries the model tag that produced
it, so switching modes later re-embeds stale rows automatically (see
matching.ensure_embeddings) — the industrial pattern for model upgrades.
"""
import logging
from pathlib import Path

from ..config import settings
from . import ai_provider, fallback

log = logging.getLogger("findit.embeddings")

IMAGE_TAG_AI = "clip-vit-base-patch32"
IMAGE_TAG_FALLBACK = "classical-img-v1"
TEXT_TAG_AI = "minilm-l6-v2"
TEXT_TAG_FALLBACK = "hash-tfidf-v1"

_ai_tried = {"image": False, "text": False}


def _want_ai() -> bool:
    return settings.embedding_mode in ("auto", "ai")


def image_tag() -> str:
    if _want_ai() and not _ai_tried["image"]:
        _ai_tried["image"] = True
        if ai_provider._load_clip():
            return IMAGE_TAG_AI
        log.warning("CLIP unavailable (%s) -> classical image features", ai_provider._clip["error"])
    return IMAGE_TAG_FALLBACK if not _ai_tried["image"] or not ai_provider._clip["model"] else IMAGE_TAG_AI


def text_tag() -> str:
    if _want_ai() and not _ai_tried["text"]:
        _ai_tried["text"] = True
        if ai_provider._load_text():
            return TEXT_TAG_AI
        log.warning("MiniLM unavailable (%s) -> hashing TF text vectors", ai_provider._text["error"])
    return TEXT_TAG_FALLBACK if not _ai_tried["text"] or not ai_provider._text["model"] else TEXT_TAG_AI


def embed_image(image_path: str | Path) -> tuple[list[float], str]:
    if _want_ai() and image_tag() == IMAGE_TAG_AI:
        vec = ai_provider.clip_image_vector(str(image_path))
        if vec:
            return vec, IMAGE_TAG_AI
    return fallback.image_vector(image_path), IMAGE_TAG_FALLBACK


def embed_text(text: str) -> tuple[list[float], str]:
    if _want_ai() and text_tag() == TEXT_TAG_AI:
        vec = ai_provider.minilm_text_vector(text)
        if vec:
            return vec, TEXT_TAG_AI
    return fallback.text_vector(text), TEXT_TAG_FALLBACK


def peek_mode() -> dict:
    """Mode report WITHOUT triggering a model download (safe for /api/health)."""
    from . import ai_provider as _ai

    img = IMAGE_TAG_FALLBACK
    if _want_ai() and _ai._clip["model"] is not None:
        img = IMAGE_TAG_AI
    txt = TEXT_TAG_FALLBACK
    if _want_ai() and _ai._text["model"] is not None:
        txt = TEXT_TAG_AI
    return {
        "requested": settings.embedding_mode,
        "image_model": img,
        "text_model": txt,
        "ai_image_loaded": _ai._clip["model"] is not None,
        "ai_image_error": _ai._clip["error"],
        "ai_text_loaded": _ai._text["model"] is not None,
        "ai_text_error": _ai._text["error"],
        "note": "AI models load lazily on first embedding if torch is installed; classical features are the fallback.",
    }


def active_mode() -> dict:
    """Cheap, human-readable mode report for /api/health (loads lazily once)."""
    return {
        "requested": settings.embedding_mode,
        "image_model": image_tag(),
        "text_model": text_tag(),
        "image_fallback_active": image_tag() == IMAGE_TAG_FALLBACK,
        "text_fallback_active": text_tag() == TEXT_TAG_FALLBACK,
    }
