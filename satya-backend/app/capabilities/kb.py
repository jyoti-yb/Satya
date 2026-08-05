"""
Small curated knowledge base about how Satya works + listing best-practices, with cheap
embedding retrieval (reuses the active text encoder, so it works offline under 'hashing').
The chatbot answers from THIS + the seller's own catalogue data — never free-form model
knowledge — which is most of the guardrail.
"""
from __future__ import annotations
import re
import numpy as np
from ..adapters import embeddings

SNIPPETS = [
    ("risk_meaning", "Your return-risk score predicts how likely a listing is to be returned, "
     "before any sale. It's shown as a band: Green (low), Yellow (watch it), Red (high)."),
    ("bands", "Green means low return risk, Yellow means worth improving, Red means high return "
     "risk. Satya predicts this at listing time so you can fix issues before returns happen."),
    ("identity_vs_quality", "Satya separates what the product IS (category, fabric, colour, fit — "
     "its identity) from how well the listing is presented (quality). Fixes change presentation, "
     "not identity, so your listing keeps being compared to the same similar products."),
    ("fix_fabric", "Stating the fabric in your listing lowers returns — buyers return items when "
     "the material isn't what they expected. Add the fabric to your title or description."),
    ("fix_size_chart", "A complete size chart is the single biggest lever on fit-related returns. "
     "Add exact measurements, not just S/M/L."),
    ("fix_colour", "Name the colour specifically (e.g. 'navy blue', not 'blue' or 'assorted'). "
     "Vague colour names drive 'not as described' returns."),
    ("photo_mismatch", "If your photo shows a different colour or fabric than your text says, "
     "buyers feel misled and return more. Satya flags photo-vs-listing mismatches for you to fix."),
    ("how_fix_works", "When Satya suggests a fix, it shows the exact predicted drop in return risk. "
     "Applying the fix re-scores the listing so the drop you see is the drop you get."),
    ("ocr_checks", "Satya reads text printed on your product image (like fabric or price) and warns "
     "you if it disagrees with your listing details."),
    ("raise_ticket", "For account, payment, or technical problems Satya can't fix directly, you can "
     "raise a support ticket and a human will follow up."),
    ("voice", "You can describe your product by voice in Hindi, Tamil, or Telugu — Satya transcribes "
     "it into your listing description."),
]

_ids = [s[0] for s in SNIPPETS]
_texts = [s[1] for s in SNIPPETS]
_mat: np.ndarray | None = None


def _matrix() -> np.ndarray:
    global _mat
    if _mat is None:
        _mat = np.vstack([embeddings.embed_text(t) for t in _texts]).astype(np.float32)
    return _mat


def retrieve(query: str, k: int = 3) -> list[str]:
    q = embeddings.embed_text(query)
    sims = _matrix() @ q
    # keyword-overlap boost: the offline hashing encoder is coarse, so back it with literal
    # word overlap. This makes common English questions land on the right snippet reliably.
    qwords = set(re.findall(r"[a-z]{3,}", query.lower()))
    overlap = np.array(
        [len(qwords & set(re.findall(r"[a-z]{3,}", t.lower()))) for t in _texts], dtype=float
    )
    score = sims + 0.12 * overlap
    top = np.argsort(-score)[:k]
    return [_texts[i] for i in top if score[i] > 0]
