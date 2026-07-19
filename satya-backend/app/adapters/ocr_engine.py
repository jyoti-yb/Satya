"""
Multilingual OCR engine (real, opt-in). Reads text baked onto product images —
price/fabric/size labels, brand stamps, promo overlays — including Devanagari/Tamil/
Telugu. Enabled with SATYA_OCR_ENABLED=true; lazy-imports so the app runs without it.

Default engine is EasyOCR (English + the seller's script). PaddleOCR is an alternative
with stronger scene-text accuracy — swap by setting SATYA_OCR_ENGINE=paddle. Both fetch
model weights on first use, so this only works where that download is reachable; the
offline/test path (planted OCR text) lives in capabilities/ocr.py.
"""
from __future__ import annotations
import io
_reader = None


def _load():
    global _reader
    if _reader is None:
        from ..config import settings
        langs = {"hi": ["hi", "en"], "ta": ["ta", "en"], "te": ["te", "en"]}.get(
            getattr(settings, "ocr_lang", "en"), ["en"])
        import easyocr  # lazy: pulls torch
        _reader = easyocr.Reader(langs, gpu=False)
    return _reader


def read_text(image_bytes: bytes) -> list[str]:
    """Return the list of text strings detected in the image."""
    from PIL import Image
    import numpy as np
    reader = _load()
    img = np.array(Image.open(io.BytesIO(image_bytes)).convert("RGB"))
    return [txt for (_box, txt, conf) in reader.readtext(img) if conf and conf > 0.3]
