"""
Phase 2 — image<->text consistency verification.

Reads what the PRODUCT IMAGE actually shows and compares to the STATED attributes, using
the multimodal model's shared space (zero-shot). This is a QUALITY signal — a risk-model
input (grounds photo_text_color_match, previously mocked) and a clarification trigger —
never identity, so it stays out of the embedding.

Backends:
  * groq (Path A, hosted vision): one structured Llama-4-Scout call per image reads colour,
    pattern, and a photo-vs-text FIT judgement — grounding photo_text_color_match AND
    photo_text_fit_match, plus colour/pattern findings. No local model/torch.
  * fashion_siglip: real zero-shot. Embed the image once; for each verifiable attribute,
    embed candidate phrases and softmax the image·text similarities to read the most
    likely value + confidence, then compare to what the seller stated.
  * local_multimodal / offline: read a planted ground truth from the image bytes
    (b"SATYA_GT:{json}\\n") so the whole mismatch->clarify->correct loop is testable
    without the model. No marker -> can't observe -> fall back to self-reported.
  * photo present but no backend: self-reported flags (backward compatible).
  * NO photo at all: UNVERIFIED — colour and fit both read as 0 (risk), since we can't give
    a listing credit for a photo it never uploaded.

Verified attributes: COLOR (feeds photo_text_color_match) and PATTERN (finding). FIT feeds
photo_text_fit_match on the groq path (siglip/planted leave it self-reported). Observations
are cached by image ref, so a photo is read at most once — and re-analysis after a fix
reuses the cached observation (no repeat vision call).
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


def _self_reported(attributes: dict, has_image: bool = True) -> dict:
    # No photo at all -> we cannot verify colour or fit, so we do NOT give the listing the
    # benefit of the doubt: both checks read as UNVERIFIED (0), which the risk model treats
    # as risk (photo↔fit and photo↔colour are its heaviest features). A listing with a photo
    # but no vision backend stays benign (1) for backward compatibility.
    if not has_image:
        return {"color_match": 0, "fit_match": 0, "findings": [], "source": "no_photo"}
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


def _observe_vlm(ref: str, category: str, attributes: dict) -> dict | None:
    """Groq hosted-vision read (Path A): one structured call reads colour, pattern and a
    fit-consistency judgement against the listing text. No local model/torch."""
    from ..adapters import vision_llm
    listing_text = " ".join(
        str(attributes.get(k) or "") for k in ("title", "description", "product_type")
    ).strip()
    r = vision_llm.read_attributes(images.load(ref), config.COLORS, config.PATTERNS,
                                   config.CATEGORIES, listing_text, category)
    color = _norm(r.get("color"))
    pattern = _norm(r.get("pattern"))
    garment = _norm(r.get("garment_type"))
    return {
        "garment": "" if garment in ("", "unknown") else garment,
        "garment_conf": float(r.get("garment_confidence") or 0),
        "color": "" if color in ("", "unknown") else color,
        "color_conf": float(r.get("color_confidence") or 0),
        "pattern": "" if pattern in ("", "unknown") else pattern,
        "pattern_conf": float(r.get("pattern_confidence") or 0),
        "fit_match": 1 if bool(r.get("fit_consistent", True)) else 0,
        "fit_conf": float(r.get("fit_confidence") or 0),
    }


def _observe(ref: str, category: str, attributes: dict | None = None) -> dict | None:
    if ref in _obs_cache:
        return _obs_cache[ref]
    if not images.exists(ref):
        return None
    try:
        if settings.embed_backend == "fashion_siglip":
            obs = _observe_siglip(ref, category)
        elif settings.embed_backend == "local_multimodal":
            obs = _observe_planted(ref)
        elif settings.vision_llm_backend == "groq":
            obs = _observe_vlm(ref, category, attributes or {})
        else:
            obs = None
    except Exception:
        obs = None                       # any vision failure -> fall back to self-reported
    if obs is not None:
        _obs_cache[ref] = obs
    return obs


# --------------------------------------------------------------------------- verify
def verify(image_refs: list[str] | None, attributes: dict) -> dict:
    if not image_refs:                                        # no photo -> unverified -> risky
        return _self_reported(attributes, has_image=False)
    vision_on = settings.embed_backend in _MULTIMODAL or settings.vision_llm_backend == "groq"
    if not vision_on:                                         # photo present, no backend -> benign
        return _self_reported(attributes, has_image=True)

    category = _norm(attributes.get("category"))
    obs = None
    for ref in image_refs:                       # primary image = first observable one
        obs = _observe(ref, category, attributes)
        if obs is not None:
            break
    if obs is None:
        return _self_reported(attributes, has_image=True)

    obs_source = "vision_llm" if settings.vision_llm_backend == "groq" \
        and settings.embed_backend not in _MULTIMODAL else settings.embed_backend
    findings, color_match = [], 1

    # CATEGORY first: a wrong garment (saree photo on a kurti listing) is the most
    # consequential mismatch. When the photo confidently shows a different garment than the
    # listed category, the photo does NOT represent this product — so both photo checks fail
    # (risk spikes via the model's heaviest features) and we raise a top-priority clarification.
    stated_category = _norm(attributes.get("category"))
    if stated_category and obs.get("garment") and obs.get("garment_conf", 0) >= config.VERIFY_CONF_MIN \
            and obs["garment"] != stated_category:
        findings.append({"attribute": "category", "stated": stated_category,
                         "observed": obs["garment"], "confidence": round(obs["garment_conf"], 3),
                         "source": obs_source})
        return {"color_match": 0, "fit_match": 0, "findings": findings, "source": obs_source}

    stated_color = _norm(attributes.get("primary_color"))
    if stated_color and obs.get("color") and obs["color_conf"] >= config.VERIFY_CONF_MIN \
            and obs["color"] != stated_color:
        color_match = 0
        findings.append({"attribute": "primary_color", "stated": stated_color,
                         "observed": obs["color"], "confidence": round(obs["color_conf"], 3),
                         "source": obs_source})

    stated_pattern = _norm(attributes.get("pattern"))
    if stated_pattern and obs.get("pattern") and obs["pattern_conf"] >= config.VERIFY_CONF_MIN \
            and obs["pattern"] != stated_pattern:
        findings.append({"attribute": "pattern", "stated": stated_pattern,
                         "observed": obs["pattern"], "confidence": round(obs["pattern_conf"], 3),
                         "source": obs_source})

    # FIT: the Groq read judges photo-vs-text fit and grounds photo_text_fit_match (a top risk
    # feature). siglip/planted don't observe fit, so it stays self-reported there.
    if "fit_match" in obs and obs.get("fit_conf", 0) >= config.VERIFY_CONF_MIN:
        fit_match = int(obs["fit_match"])
    else:
        fit_match = int(attributes.get("photo_fit_match", 1))

    return {"color_match": color_match, "fit_match": fit_match,
            "findings": findings, "source": obs_source}


def invalidate(image_refs: list[str] | None) -> None:
    for ref in (image_refs or []):
        _obs_cache.pop(ref, None)