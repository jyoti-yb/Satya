"""
OCR contradiction checks (Phase 3).

Reads the text baked onto the product image and compares two things that have clear
stated counterparts and are strong "not as described" return drivers:

  * FABRIC — a fabric word on the image that disagrees with the stated fabric. Fabric is
    identity, so this behaves like the Phase-2 colour mismatch: fire a clarification,
    and correcting it re-embeds (knowledge fix).
  * PRICE — a price on the image that differs from the listed price beyond a tolerance.
    (MRP-vs-selling gaps are common, so we don't assert who's right — we ASK.)

Discipline: fire ONLY on a confident contradiction. If no fabric word / no price is
found on the image, there's no finding — absence is not a contradiction. This is a
QUALITY signal (findings + clarifications), never identity, and adds no trained feature.
"""
from __future__ import annotations
import re
from ..config import settings, FABRIC_SYNONYMS, OCR_PRICE_TOLERANCE
from ..adapters import ocr

_PRICE_RE = re.compile(r"(?:\u20b9|rs\.?|inr)\s*([0-9][0-9,]{1,7})", re.IGNORECASE)
# reverse index: synonym token -> canonical fabric
_FAB_INDEX = {syn.lower(): canon for canon, syns in FABRIC_SYNONYMS.items() for syn in syns}


def _norm(v) -> str:
    return str(v or "").strip().lower()


def _find_fabric(text: str) -> str | None:
    t = text.lower()
    for syn, canon in _FAB_INDEX.items():
        if syn in t:
            return canon
    return None


def _find_price(text: str) -> float | None:
    m = _PRICE_RE.search(text)
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", ""))
    except ValueError:
        return None


def check(image_refs: list[str] | None, attributes: dict) -> dict:
    if settings.ocr_backend == "off" or not image_refs:
        return {"findings": [], "ocr_text": ""}
    lines = ocr.extract_all(image_refs)
    if not lines:
        return {"findings": [], "ocr_text": ""}
    text = " ".join(lines)
    findings = []

    stated_fabric = _norm(attributes.get("fabric"))
    obs_fabric = _find_fabric(text)
    if stated_fabric and obs_fabric and obs_fabric != stated_fabric:
        findings.append({"attribute": "fabric", "stated": stated_fabric,
                         "observed": obs_fabric, "confidence": 0.9, "source": "ocr"})

    stated_price = attributes.get("price")
    obs_price = _find_price(text)
    if stated_price and obs_price:
        gap = abs(obs_price - float(stated_price)) / max(float(stated_price), 1.0)
        if gap > OCR_PRICE_TOLERANCE:
            findings.append({"attribute": "price", "stated": int(float(stated_price)),
                             "observed": int(obs_price), "confidence": round(min(gap, 1.0), 2),
                             "source": "ocr"})

    return {"findings": findings, "ocr_text": text}


def invalidate(image_refs: list[str] | None) -> None:
    ocr.invalidate(image_refs)
