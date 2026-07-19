"""
Auto-triage a support ticket into {category, severity}. Groq classifies when enabled;
otherwise a transparent keyword heuristic runs (always-on, offline). This is where AI
earns its place in support — light classification, not auto-resolution.
"""
from __future__ import annotations
from ..config import settings
from ..adapters import groq_chat

CATEGORIES = ["bug", "listing_help", "payment", "policy", "other"]
SEVERITIES = ["low", "medium", "high"]

_CAT_KEYWORDS = {
    "payment": ["payment", "payout", "refund", "settlement", "bank", "money", "invoice", "charge", "credit"],
    "policy": ["policy", "penalty", "blocked", "banned", "quality score", "return rate", "compliance", "rule"],
    "listing_help": ["listing", "catalog", "catalogue", "upload", "image", "photo", "sku", "title", "price", "size chart"],
}
# malfunction phrases -> bug (a "not working" beats incidental feature nouns), unless the
# ticket is clearly about payment/policy (those route to their team first).
_BUG_PHRASES = ["not working", "doesn't work", "isn't working", "broken", "crash", "error",
                "fails", "failing", "keeps failing", "stuck", "glitch", "500", "bug", "won't load"]
_HIGH = ["urgent", "asap", "immediately", "blocked", "can't sell", "cannot sell", "lost", "fraud", "money", "payout", "crash", "down"]
_LOW = ["how do i", "how to", "question", "wondering", "suggestion", "clarify", "where is"]


def _heuristic(title: str, body: str) -> dict:
    t = f"{title} {body}".lower()
    if any(k in t for k in _CAT_KEYWORDS["payment"]):
        category = "payment"
    elif any(k in t for k in _CAT_KEYWORDS["policy"]):
        category = "policy"
    elif any(k in t for k in _BUG_PHRASES):
        category = "bug"
    elif any(k in t for k in _CAT_KEYWORDS["listing_help"]):
        category = "listing_help"
    else:
        category = "other"
    severity = "medium"
    if any(k in t for k in _HIGH):
        severity = "high"
    elif any(k in t for k in _LOW):
        severity = "low"
    return {"category": category, "severity": severity}


def classify(title: str, body: str) -> dict:
    if settings.chat_backend == "groq" and settings.groq_api_key:
        try:
            prompt = (
                "Classify this seller support ticket. Reply ONLY as JSON "
                '{"category": one of ["bug","listing_help","payment","policy","other"], '
                '"severity": one of ["low","medium","high"]}.\n'
                f"Title: {title}\nBody: {body}"
            )
            import json
            raw = groq_chat.chat([{"role": "user", "content": prompt}], max_tokens=40, temperature=0)
            i, j = raw.find("{"), raw.rfind("}")
            d = json.loads(raw[i:j + 1])
            cat = d.get("category") if d.get("category") in CATEGORIES else "other"
            sev = d.get("severity") if d.get("severity") in SEVERITIES else "medium"
            return {"category": cat, "severity": sev}
        except Exception:
            pass
    return _heuristic(title, body)
