"""
OCR text extraction from product images (Phase 3).

Backends (SATYA_OCR_BACKEND):
  * off (default): OCR disabled — returns no text (zero-dep path).
  * easyocr: real multilingual OCR (English + Devanagari/Tamil/Telugu). Lazy-imports
    easyocr/torch and fetches recogniser weights on first use. Runs worker-side.
  * planted: offline/test — reads a planted "SATYA_OCR:<text>\\n" marker from the image
    bytes, so the whole contradiction->clarify->correct loop is testable without the
    engine. Harmless on real images (no marker -> no text).

Text is cached by image ref, so a photo is OCR'd at most once and re-analysis after a fix
reuses the cached read (no repeat OCR).
"""
from __future__ import annotations
from ..config import settings
from ..services import images

_reader = None
_cache: dict[str, list[str]] = {}


def _load_easyocr():
    global _reader
    if _reader is None:
        import easyocr  # lazy: pulls torch
        # Latin pairs with one Indic script per reader; English + Hindi covers the demo,
        # extend langs per marketplace. (Tamil/Telugu -> separate reader instances.)
        _reader = easyocr.Reader(["en", "hi"], gpu=False)
    return _reader


def _extract_easyocr(data: bytes) -> list[str]:
    import numpy as np
    from PIL import Image
    import io
    img = np.array(Image.open(io.BytesIO(data)).convert("RGB"))
    return [str(t) for t in _load_easyocr().readtext(img, detail=0)]


def _extract_planted(data: bytes) -> list[str]:
    marker = b"SATYA_OCR:"
    idx = data.find(marker)
    if idx < 0:
        return []
    tail = data[idx + len(marker):]
    end = tail.find(b"\n")
    blob = tail[:end] if end >= 0 else tail
    return blob.decode("utf-8", "ignore").split("|")


def extract_ref(ref: str) -> list[str]:
    if settings.ocr_backend == "off" or not images.exists(ref):
        return []
    if ref in _cache:
        return _cache[ref]
    data = images.load(ref)
    lines = _extract_easyocr(data) if settings.ocr_backend == "easyocr" else _extract_planted(data)
    _cache[ref] = lines
    return lines


def extract_all(image_refs: list[str] | None) -> list[str]:
    out: list[str] = []
    for ref in (image_refs or []):
        out.extend(extract_ref(ref))
    return out


def invalidate(image_refs: list[str] | None) -> None:
    for ref in (image_refs or []):
        _cache.pop(ref, None)
