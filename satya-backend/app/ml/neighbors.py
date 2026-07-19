"""
Shared neighbour selection — used by BOTH inference (pgvector candidates) and
offline training (numpy candidates), so the cohort statistic is computed identically
in both places (no train/inference skew).

Given candidate rows already restricted to the hard metadata filters (same category,
same gender), rank by cosine similarity with a small same-price-band preference, take
the k nearest, and return their mean realised return rate. This mirrors the two-stage
"retrieve broad, then filter to the comparable cohort" pattern.
"""
from ..config import BASE_RATE, NEIGHBORS_K


def select(candidates: list[dict], price_band: int, k: int = NEIGHBORS_K) -> dict:
    """candidates: [{sku_id, outcome, price_band, sim}], sim = cosine similarity.
    Returns {return_rate, n, samples}."""
    if not candidates:
        return {"return_rate": BASE_RATE, "n": 0, "samples": []}
    # same-price-band items score a small bonus so the cohort skews to comparable price
    ranked = sorted(
        candidates,
        key=lambda r: r["sim"] + (0.05 if r.get("price_band") == price_band else 0.0),
        reverse=True,
    )[:k]
    outcomes = [r["outcome"] for r in ranked]
    return {
        "return_rate": float(sum(outcomes) / len(outcomes)),
        "n": len(outcomes),
        "samples": [r["sku_id"] for r in ranked],
    }
