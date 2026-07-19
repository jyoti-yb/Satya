"""
CLIP self-consistency (vision). In production CLIP reads the implied colour/fit off
the product photo zero-shot and compares to the stated text; the result is cached
by image hash so re-analysis after a fix is free (no repeat vision call).

Lazy-imports sentence-transformers so the app runs without torch. When CLIP is
disabled (SATYA_CLIP_ENABLED=false, the default for CPU-only demos), the worker
falls back to the cached self-consistency flags carried on the listing attributes
(photo_color_match / photo_fit_match). The interface below does not change when
you turn CLIP on.
"""
from __future__ import annotations
import hashlib
_model = None
_cache: dict[str, dict] = {}          # image_sha256 -> implied attributes (in-process cache)


def _load():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer  # lazy: pulls torch
        from ..config import settings
        _model = SentenceTransformer(settings.clip_model)
    return _model


def implied_attributes(image_bytes: bytes, candidates: dict) -> dict:
    """candidates: {'color': [...], 'fit': [...]}. Returns best-matching phrase per axis.
    Cached by image content hash so the same photo is never embedded twice."""
    key = hashlib.sha256(image_bytes).hexdigest()
    if key in _cache:
        return _cache[key]
    from PIL import Image
    import io
    model = _load()
    img_emb = model.encode(Image.open(io.BytesIO(image_bytes)))
    out = {}
    for axis, phrases in candidates.items():
        txt = model.encode(phrases)
        sims = txt @ img_emb
        out[axis] = phrases[int(sims.argmax())]
    _cache[key] = out
    return out
