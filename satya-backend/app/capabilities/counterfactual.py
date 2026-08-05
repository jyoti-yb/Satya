"""
Counterfactual fix. SHAP says what drove the score; it does NOT say the minimal
edit that changes it. So for each EDITABLE feature we flip it toward its healthier
value, RE-PREDICT, and measure the REAL risk drop, recommending the largest. The
number the seller sees is computed, not asserted.

Faithful by construction: the non-editable features (neighbor_return_rate,
category_*) are held fixed and the embedding is identity-only, so applying the
recommended edit in reality reproduces exactly this predicted new_risk.
"""
from .. import config
from ..ml import scorer


def ranked_fixes(vec, base_risk: float, k: int = 3) -> list[dict]:
    """Every editable feature whose healthy flip actually reduces risk, ranked by the
    REAL measured drop (largest first), capped at k.

    Each entry is an INDEPENDENT counterfactual from the same base vector — "if you fix
    only this, risk drops by delta" — never a cumulative/sequential estimate. That is
    what keeps every entry faithful: applying any one of them alone and re-scoring
    reproduces exactly its predicted new_risk (the non-editable features — neighbours,
    category, photo checks — are held fixed and the embedding is identity-only, so the
    listing does not move in vector space). When the seller applies one, the listing is
    re-analysed and the remaining fixes are re-ranked against the new, lower base.
    """
    out = []
    for name in config.EDITABLE_FEATURES:
        i = config.FEATURE_INDEX[name]
        better = config.BETTER_VALUE[name]
        if better is None or vec[i] == better:
            continue
        trial = vec.copy()
        trial[i] = better
        new_risk = scorer.predict(trial)
        delta = base_risk - new_risk
        if delta <= 0:
            continue
        out.append({"feature": name, "new_risk": float(new_risk),
                    "delta": float(delta), "message": config.FIX_MESSAGES.get(name, name)})
    out.sort(key=lambda f: f["delta"], reverse=True)
    return out[:k]


def best_fix(vec, base_risk: float) -> dict | None:
    """The single highest-impact fix (or None). Thin wrapper over ranked_fixes so the
    'best' and the ranked list can never disagree."""
    ranked = ranked_fixes(vec, base_risk, k=1)
    return ranked[0] if ranked else None
