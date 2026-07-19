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


def best_fix(vec, base_risk: float) -> dict | None:
    best = None
    for name in config.EDITABLE_FEATURES:
        i = config.FEATURE_INDEX[name]
        better = config.BETTER_VALUE[name]
        if better is None or vec[i] == better:
            continue
        trial = vec.copy()
        trial[i] = better
        new_risk = scorer.predict(trial)
        delta = base_risk - new_risk
        if best is None or delta > best["delta"]:
            best = {"feature": name, "new_risk": float(new_risk),
                    "delta": float(delta), "message": config.FIX_MESSAGES.get(name, name)}
    if best is None or best["delta"] <= 0:
        return None
    return best
