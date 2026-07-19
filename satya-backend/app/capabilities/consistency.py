"""
Phase 2 — image<->text consistency verification.

Reads what the PRODUCT IMAGE actually shows and compares to the STATED attributes, using
the multimodal model's shared space (zero-shot). This is a QUALITY signal — a risk-model
input (grounds photo_text_color_match, previously mocked) and a clarification trigger —
never identity, so it stays out of the embedding.

Backends:
  * fashion_siglip: real zero-shot. Embed the image once; for each verifiable attribute,
    embed candidate phrases and softmax the image·text similarities to read the most
    likely value + confidence, then compare to what the seller stated.
  * local_multimodal / offline: read a planted ground truth from the image bytes
    (b"SATYA_GT:{json}\\n") so the whole mismatch->clarify->correct loop is testable
    without the model. No marker -> can't observe -> fall back to self-reported.
  * text-only / no image: self-reported flags (backward compatible).

Verified attributes are visually robust only: COLOR (feeds photo_text_color_match) and
PATTERN (finding only). FIT stays self-reported (deferred to the Phase 4 vision LLM).
Observations are cached by image ref, so a photo is read at most once — and re-analysis
after a fix reuses the cached observation (no repeat vision call).
"""
from __future__ import annotations
import json
import numpy as np
from ..config import settings
from .. import config
from ..services import images

_obs_cache: dict[str, dict] = {}     # image ref -> {color, color_conf, pattern, pattern_conf}
_MULTIMODAL = {"fashion_siglip", "local_multimodal"}


def _norm(v) -> str:
    return str(v or "").strip().lower()


def _softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - x.max())
    return e / e.sum()


def _self_reported(attributes: dict) -> dict:
    return {"color_match": int(attributes.get("photo_color_match", 1)),
            "fit_match": int(attributes.get("photo_fit_match", 1)),
            "findings": [], "source": "self_reported"}


# ------------------------------------------------------------- observation (per image)
def _observe_siglip(ref: str, category: str) -> dict | None:
    from ..adapters import multimodal
    img = multimodal.encode_image(images.load(ref))          # unit image vector (shared space)

    def zshot(candidates, prompt):
        sims = np.array([float(img @ multimodal.encode_text(prompt.format(v=v, cat=category)))
                         for v in candidates])
        p = _softmax(sims)
        i = int(p.argmax())
        return candidates[i], float(p[i])

    color, color_conf = zshot(config.COLORS, config.VERIFY_COLOR_PROMPT)
    pattern, pattern_conf = zshot(config.PATTERNS, config.VERIFY_PATTERN_PROMPT)
    return {"color": color, "color_conf": color_conf,
            "pattern": pattern, "pattern_conf": pattern_conf}


def _observe_planted(ref: str) -> dict | None:
    """Offline/test: read a planted ground truth marker from the image bytes."""
    data = images.load(ref)
    marker = b"SATYA_GT:"
    idx = data.find(marker)
    if idx < 0:
        return None
    tail = data[idx + len(marker):]
    end = tail.find(b"\n")
    blob = tail[:end] if end >= 0 else tail
    try:
        gt = json.loads(blob.decode("utf-8", "ignore"))
    except Exception:
        return None
    return {"color": _norm(gt.get("color")), "color_conf": 1.0,
            "pattern": _norm(gt.get("pattern")), "pattern_conf": 1.0}


def _observe(ref: str, category: str) -> dict | None:
    if ref in _obs_cache:
        return _obs_cache[ref]
    if not images.exists(ref):
        return None
    if settings.embed_backend == "fashion_siglip":
        obs = _observe_siglip(ref, category)
    elif settings.embed_backend == "local_multimodal":
        obs = _observe_planted(ref)
    else:
        obs = None
    if obs is not None:
        _obs_cache[ref] = obs
    return obs


# --------------------------------------------------------------------------- verify
def verify(image_refs: list[str] | None, attributes: dict) -> dict:
    if settings.embed_backend not in _MULTIMODAL or not image_refs:
        return _self_reported(attributes)

    category = _norm(attributes.get("category"))
    obs = None
    for ref in image_refs:                       # primary image = first observable one
        obs = _observe(ref, category)
        if obs is not None:
            break
    if obs is None:
        return _self_reported(attributes)

    findings, color_match = [], 1
    stated_color = _norm(attributes.get("primary_color"))
    if stated_color and obs.get("color") and obs["color_conf"] >= config.VERIFY_CONF_MIN \
            and obs["color"] != stated_color:
        color_match = 0
        findings.append({"attribute": "primary_color", "stated": stated_color,
                         "observed": obs["color"], "confidence": round(obs["color_conf"], 3)})

    stated_pattern = _norm(attributes.get("pattern"))
    if stated_pattern and obs.get("pattern") and obs["pattern_conf"] >= config.VERIFY_CONF_MIN \
            and obs["pattern"] != stated_pattern:
        findings.append({"attribute": "pattern", "stated": stated_pattern,
                         "observed": obs["pattern"], "confidence": round(obs["pattern_conf"], 3)})

    return {"color_match": color_match,
            "fit_match": int(attributes.get("photo_fit_match", 1)),
            "findings": findings, "source": settings.embed_backend}


def invalidate(image_refs: list[str] | None) -> None:
    for ref in (image_refs or []):
        _obs_cache.pop(ref, None)
