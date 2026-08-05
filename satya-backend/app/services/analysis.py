"""
Request-side helpers — the CHEAP, synchronous path the seller actually hits.

Nothing here runs a model. `save_and_enqueue` writes the row + identity vector and
drops a job; `status` reads the precomputed score. The heavy work is the worker's.
"""
from ..db import listings, scores, jobs
from ..adapters import embeddings
from ..capabilities import consistency
from ..ml import features as F, text_signals
from .. import config
from ..config import IDENTITY_ATTRS


def save_and_enqueue(sku_id: str, seller_id: str, attributes: dict, lang: str = "en",
                     state: str = "draft") -> dict:
    """Instant save: embed identity (cheap, no model), upsert, enqueue analysis.
    Returns immediately — the score lands later via the worker + NOTIFY/SSE."""
    attributes = {**attributes, "sku_id": sku_id, "seller_id": seller_id}
    # DISCLOSURE quality is derived from the seller's own copy (title + description),
    # never self-reported — this is the single source of truth for fabric_stated /
    # color_specificity. Identity (fabric/colour values) is left exactly as entered.
    attributes = text_signals.apply_disclosure_signals(attributes)
    image_refs = attributes.get("image_refs") or []
    emb = embeddings.embed(attributes, image_refs)      # identity = text (+ image) fused
    listings.upsert(sku_id, seller_id, state, attributes, emb)
    job_id = jobs.enqueue(sku_id, lang=lang)
    return {"sku_id": sku_id, "state": state, "job_id": job_id, "analysis": "queued"}


def status(sku_id: str) -> dict:
    """The Checkout/Seller read path — never 404 for a known SKU, never blocks.
    Returns the last good score plus whether a fresh analysis is in flight."""
    row = listings.get(sku_id)
    if row is None:
        return {"sku_id": sku_id, "known": False}
    score = scores.get_score(sku_id)
    q = jobs.status_for(sku_id)
    updating = (q in ("queued", "running")) or (score is not None and score.get("stale_flag") == 1)
    if score is None:
        return {"sku_id": sku_id, "known": True, "risk_score": None, "risk_tier": None,
                "action": None, "updating": True, "recommended_fix": None,
                "recommended_fixes": [], "clarification": None}
    return {
        "sku_id": sku_id,
        "known": True,
        "risk_score": score["score"],
        "risk_tier": _tier_from_score(score["score"]),
        "confidence": score["confidence"],
        "confidence_tier": score["confidence_tier"],
        "action": score["action"],
        "recommended_fix": score["recommended_fix"],
        "recommended_fixes": score.get("recommended_fixes") or [],
        "clarification": score["clarification"],
        "findings": score.get("findings", []),
        "explanation": score.get("explanation"),
        "updating": bool(updating),
        "version": score["version"],
        "computed_at": score["computed_at"].isoformat() if score.get("computed_at") else None,
    }


def _tier_from_score(s: float) -> str:
    if s is None:
        return "UNKNOWN"
    return "HIGH" if s >= config.RISK_STRONG else "MEDIUM" if s >= config.RISK_SOFT else "LOW"


# --- the "money moment": apply a fix / answer a question, then re-enqueue --------
def apply_fix(sku_id: str, feature: str, lang: str = "en") -> dict:
    attrs = listings.get_attributes(sku_id)
    if attrs is None:
        return {"sku_id": sku_id, "known": False}
    _apply(attrs, feature)
    listings.update_attributes(sku_id, attrs)           # identity/vector untouched -> faithful
    job_id = jobs.enqueue(sku_id, lang=lang)
    return {"sku_id": sku_id, "applied": feature, "job_id": job_id, "analysis": "queued"}


def answer_clarification(sku_id: str, attribute: str, value, lang: str = "en") -> dict:
    row = listings.get(sku_id)
    if row is None:
        return {"sku_id": sku_id, "known": False}
    attrs = dict(row["attributes"])
    image_refs = row.get("image_refs") or []

    if attribute in IDENTITY_ATTRS:
        # a consistency-mismatch correction (e.g. primary_color): the seller is fixing an
        # IDENTITY value, so this legitimately re-embeds and re-cohorts (a knowledge update,
        # not a counterfactual quality fix). Invalidate the cached image observation so the
        # re-analysis re-verifies against the corrected text.
        attrs[attribute] = value
        emb = embeddings.embed(attrs, image_refs)
        listings.upsert(sku_id, row["seller_id"], row["state"], attrs, emb)
        consistency.invalidate(image_refs)
    else:
        # disclosure prompts -> set a quality key, identity/vector untouched (stable cohort)
        if attribute == "size_chart_complete":
            attrs["size_chart_complete"] = True
        elif attribute == "fabric_stated":
            attrs["fabric_stated"] = True
        elif attribute == "color_specificity":
            attrs["color_specificity"] = 2
        else:
            attrs[attribute] = value
        listings.update_attributes(sku_id, attrs)

    job_id = jobs.enqueue(sku_id, lang=lang)
    return {"sku_id": sku_id, "answered": attribute, "job_id": job_id, "analysis": "queued"}


def _apply(attrs: dict, feature: str) -> None:
    """Flip a QUALITY/DISCLOSURE feature toward healthy. Never touches an identity
    value (fabric, primary_color, ...), so the embedding does not move -> the applied
    risk drop reproduces the counterfactual's predicted drop (faithfulness)."""
    if feature == "fabric_stated":
        attrs["fabric_stated"] = True            # disclose the fabric (value already in identity)
    elif feature == "size_chart_complete":
        attrs["size_chart_complete"] = True
    elif feature == "color_specificity":
        attrs["color_specificity"] = 2           # name the colour specifically (true primary_color unchanged)
    elif feature == "photo_text_color_match":
        attrs["photo_color_match"] = 1
    elif feature == "photo_text_fit_match":
        attrs["photo_fit_match"] = 1