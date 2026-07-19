"""
Phase 3 — OCR contradiction checks.

Reads text printed ON the product image and compares it to the STATED listing. This is
the signal the identity embedding and zero-shot verification cannot see, and its
headline case — an on-image price that differs from the listed price — is a strong
"not as described" return driver. Quality signal only: it produces FINDINGS and a
CLARIFICATION, never a trained feature and never identity (no retrain, no vector move).

Fires only on a genuine CONTRADICTION (a cleanly-parsed on-image value that conflicts
with the stated one), never on absence — most images have no readable price/fabric and
that is normal, not a problem to surface.

Extraction backends:
  * SATYA_OCR_ENABLED=true -> real multilingual OCR (adapters/ocr_engine, EasyOCR).
  * else, planted marker (b"SATYA_OCR:...text...\\n") in the image bytes -> offline/test
    path so the whole detect->clarify->correct loop runs without the OCR model.
  * else -> no OCR (no findings).
Observations are cached by image ref (OCR runs at most once per photo).
"""
from __future__ import annotations
from ..config import settings, OCR_PRICE_TOL
from ..services import images
from ..ml import ocr_normalize

_cache: dict[str, dict] = {}     # image ref -> normalized OCR observation


def _tokens_planted(data: bytes) -> list[str] | None:
    marker = b"SATYA_OCR:"
    idx = data.find(marker)
    if idx < 0:
        return None
    tail = data[idx + len(marker):]
    end = tail.find(b"\n")
    blob = (tail[:end] if end >= 0 else tail).decode("utf-8", "ignore")
    return blob.split()


def _observe(ref: str) -> dict | None:
    if ref in _cache:
        return _cache[ref]
    if not images.exists(ref):
        return None
    data = images.load(ref)
    tokens = None
    if getattr(settings, "ocr_enabled", False):
        try:
            from ..adapters import ocr_engine
            tokens = ocr_engine.read_text(data)
        except Exception:
            tokens = None
    if tokens is None:
        tokens = _tokens_planted(data)      # offline/test path
    if tokens is None:
        return None
    obs = ocr_normalize.normalize(tokens)
    _cache[ref] = obs
    return obs


def check(image_refs: list[str] | None, attributes: dict) -> list[dict]:
    if not image_refs:
        return []
    obs = None
    for ref in image_refs:
        obs = _observe(ref)
        if obs is not None:
            break
    if obs is None:
        return []

    findings = []
    # price contradiction (identity attr -> answering re-embeds)
    stated_price = attributes.get("price")
    if obs.get("price") and stated_price:
        sp = float(stated_price)
        diff = abs(obs["price"] - sp) / max(sp, 1.0)
        if diff > OCR_PRICE_TOL:
            findings.append({"attribute": "price", "stated": round(sp),
                             "observed": obs["price"], "confidence": 0.9, "source": "ocr"})
    # fabric contradiction (identity attr -> answering re-embeds)
    stated_fabric = str(attributes.get("fabric", "")).strip().lower()
    if obs.get("fabric") and stated_fabric and obs["fabric"] != stated_fabric:
        findings.append({"attribute": "fabric", "stated": stated_fabric,
                         "observed": obs["fabric"], "confidence": 0.85, "source": "ocr"})
    # promotional text on the image (soft quality finding; no clarification)
    if obs.get("promo"):
        findings.append({"attribute": "promo_text", "stated": None,
                         "observed": "promotional text on image", "confidence": 0.7,
                         "source": "ocr", "severity": "low"})
    return findings


def invalidate(image_refs: list[str] | None) -> None:
    for ref in (image_refs or []):
        _cache.pop(ref, None)
