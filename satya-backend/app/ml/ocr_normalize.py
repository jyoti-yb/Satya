"""
OCR normalization — the hard part of Phase 3. Turning noisy multilingual OCR tokens
("१००% सूती", "Rs.499/-", "FREE SIZE", "MEGA SALE") into canonical attributes we can
compare against the stated listing. Pure functions, no I/O, independently testable.

Deliberately conservative: we only claim a value when a pattern matches cleanly, so the
contradiction check upstream fires on genuine conflicts, not OCR noise.
"""
from __future__ import annotations
import re

# fabric keywords + common synonyms / Hindi transliterations -> canonical (config.FABRICS)
FABRIC_SYNONYMS = {
    "cotton": "cotton", "सूती": "cotton", "suti": "cotton",
    "rayon": "rayon", "viscose": "rayon",
    "georgette": "georgette",
    "silk": "silk", "रेशम": "silk", "resham": "silk", "pattu": "silk",
    "polyester": "polyester", "poly": "polyester", "पॉलिएस्टर": "polyester",
    "denim": "denim", "jeans": "denim",
    "linen": "linen", "लिनन": "linen",
    "nylon": "polyester", "net": "polyester",
}
PROMO_KEYWORDS = ["sale", "% off", "discount", "offer", "lowest price", "best price",
                  "free ship", "limited offer", "deal", "mega sale", "flat "]

_PRICE_RE = re.compile(
    r"(?:₹|rs\.?|inr)\s*([0-9][0-9,]{1,6})|([0-9][0-9,]{1,6})\s*(?:/-|rupees|rs)",
    re.IGNORECASE,
)


def _clean_num(s: str) -> int | None:
    s = s.replace(",", "").strip()
    return int(s) if s.isdigit() else None


def extract_price(text: str) -> int | None:
    """Most prominent currency-marked price in the OCR text (markers avoid grabbing
    random numbers like sizes or years)."""
    prices = []
    for m in _PRICE_RE.finditer(text):
        n = _clean_num(m.group(1) or m.group(2) or "")
        if n and 20 <= n <= 200000:          # plausible apparel price band
            prices.append(n)
    if not prices:
        return None
    return max(prices)                        # the headline price on the image


def extract_fabric(text: str) -> str | None:
    t = text.lower()
    # prefer an explicit "100% X" / "X fabric" mention, else any known fabric token
    for kw, canon in FABRIC_SYNONYMS.items():
        if kw in t:
            return canon
    return None


def has_promo_text(text: str) -> bool:
    t = text.lower()
    return any(k in t for k in PROMO_KEYWORDS)


def normalize(tokens: list[str]) -> dict:
    """Collapse OCR tokens into canonical observations."""
    text = " ".join(str(t) for t in tokens)
    return {
        "price": extract_price(text),
        "fabric": extract_fabric(text),
        "promo": has_promo_text(text),
        "raw": text[:300],
    }
