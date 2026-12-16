"""Real deep-learning providers: CLIP (image) + MiniLM (text).

Loaded lazily and defensively: any failure (torch missing, weights not
downloaded, CUDA OOM on a 6 GB laptop) degrades that modality to the
classical fallback instead of crashing the request. ViT-B/32 CLIP is small
enough for CPU inference too (~0.5 s/image), so the demo works on any lab PC.
"""
import threading

from ..config import settings

_lock = threading.Lock()
_clip = {"model": None, "processor": None, "device": None, "error": None}
_text = {"model": None, "error": None}


def _load_clip():
    with _lock:
        if _clip["model"] is not None or _clip["error"]:
            return _clip["model"] is not None
        try:
            import torch
            from transformers import CLIPModel, CLIPProcessor

            device = "cuda" if torch.cuda.is_available() else "cpu"
            _clip["processor"] = CLIPProcessor.from_pretrained(settings.clip_model)
            _clip["model"] = CLIPModel.from_pretrained(settings.clip_model).to(device).eval()
            _clip["device"] = device
            return True
        except Exception as exc:  # torch absent / download failed / no network
            _clip["error"] = str(exc)[:300]
            return False


def _load_text():
    with _lock:
        if _text["model"] is not None or _text["error"]:
            return _text["model"] is not None
        try:
            from sentence_transformers import SentenceTransformer

            _text["model"] = SentenceTransformer(settings.text_model)
            return True
        except Exception as exc:
            _text["error"] = str(exc)[:300]
            return False


def clip_image_vector(image_path: str) -> list[float] | None:
    if not _load_clip():
        return None
    import torch
    from PIL import Image

    img = Image.open(image_path).convert("RGB")
    inputs = _clip["processor"](text=["a photo"], images=img, return_tensors="pt", padding=True)
    pixel_values = inputs["pixel_values"].to(_clip["device"])
    with torch.no_grad():
        out = _clip["model"].get_image_features(pixel_values=pixel_values)
    # transformers <5 returns a Tensor; >=5 returns BaseModelOutputWithPooling
    # whose pooler_output is the 512-d projected image embedding.
    if torch.is_tensor(out):
        feats = out
    elif getattr(out, "image_embeds", None) is not None:
        feats = out.image_embeds
    else:
        feats = out["pooler_output"]
    feats = feats / feats.norm(dim=-1, keepdim=True)
    return [round(float(x), 6) for x in feats[0].cpu().tolist()]


def minilm_text_vector(text: str) -> list[float] | None:
    if not _load_text():
        return None
    vec = _text["model"].encode([text], normalize_embeddings=True)[0]
    return [round(float(x), 6) for x in vec.tolist()]


def status() -> dict:
    return {
        "clip_loaded": _clip["model"] is not None,
        "clip_error": _clip["error"],
        "minilm_loaded": _text["model"] is not None,
        "minilm_error": _text["error"],
    }
