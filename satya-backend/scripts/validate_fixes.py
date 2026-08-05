"""
Post-retrain sanity check for the counterfactual fix ranking (Step 3).

Run this AFTER regenerating synthetic data + retraining the model. It exercises the
trained model directly through the same code path inference uses (counterfactual.
ranked_fixes -> scorer.predict), on hand-built feature vectors, so it needs no DB
neighbour queries — it isolates exactly what the weight rebalance changes: the model's
learned relative impact of the three EDITABLE levers.

It checks three things:
  1. A listing missing all three editable signals surfaces all three ranked fixes.
  2. The spread between the biggest and smallest fix is compressed (fixes are
     comparable, not lopsided) — the whole point of the rebalance.
  3. The top-ranked fix VARIES across listings (once a signal is already healthy or a
     cohort is riskier, size chart is no longer always #1).

Usage:
    cd satya-backend && python -m scripts.validate_fixes
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from app import config
from app.ml import scorer
from app.capabilities import counterfactual as cf

I = config.FEATURE_INDEX
N = len(config.FEATURE_NAMES)


def make_vec(*, size=0, fabric_stated=0, color=0, nbr=0.30, cat_base=0.25,
             color_match=1, fit_match=1, price_band=1, cat_enc=0, cat_count=200):
    """Build one risk-feature vector with representative non-editable values."""
    v = np.zeros(N, dtype=np.float64)
    v[I["size_chart_complete"]]    = size
    v[I["fabric_stated"]]          = fabric_stated
    v[I["color_specificity"]]      = color
    v[I["price_band"]]             = price_band
    v[I["category_encoded"]]       = cat_enc
    v[I["photo_text_color_match"]] = color_match
    v[I["photo_text_fit_match"]]   = fit_match
    v[I["neighbor_return_rate"]]   = nbr
    v[I["category_risk_baseline"]] = cat_base
    v[I["category_outcome_count"]] = cat_count
    return v


def ranked(v):
    base = scorer.predict(v)
    return base, cf.ranked_fixes(v, base, k=3)


def show(label, v):
    base, fixes = ranked(v)
    print(f"\n{label}  (base risk {base:.3f})")
    for f in fixes:
        print(f"   {f['feature']:22} → {f['new_risk']:.3f}  (−{f['delta']*100:4.1f} pts)")
    return base, fixes


def main():
    print("=" * 64)
    print("Step 3 validation — counterfactual fix ranking after retrain")
    print("=" * 64)

    # 1) everything missing -> all three fixes present, ranked
    base, fixes = show("Listing A: missing size + fabric + colour", make_vec())
    feats = [f["feature"] for f in fixes]
    assert len(fixes) == 3, f"expected 3 fixes, got {feats}"
    deltas = [f["delta"] for f in fixes if f["delta"] > 0]
    spread = (max(deltas) / min(deltas)) if min(deltas) > 0 else float("inf")
    print(f"   spread (max/min delta) = {spread:.2f}x  "
          f"(pre-rebalance this was ~2.5-3x; lower = fixes more comparable)")

    # 2) size chart already done -> fabric / colour lead (progression)
    _, f2 = show("Listing B: size chart present, missing fabric + colour",
                 make_vec(size=1))
    assert "size_chart_complete" not in [f["feature"] for f in f2]

    # 3) top fix should vary across listings, not always be size chart
    scenarios = {
        "all missing, low cohort risk":   make_vec(nbr=0.12, cat_base=0.15),
        "all missing, high cohort risk":  make_vec(nbr=0.50, cat_base=0.35),
        "colour already vague->specific": make_vec(color=1),
        "fabric already stated":          make_vec(fabric_stated=1),
    }
    tops = {}
    for name, v in scenarios.items():
        _, fs = ranked(v)
        tops[name] = fs[0]["feature"] if fs else None
    print("\nTop-ranked fix per scenario:")
    for name, t in tops.items():
        print(f"   {name:34} -> {t}")
    distinct = len(set(t for t in tops.values() if t))
    print(f"\ndistinct top fixes across scenarios = {distinct}")

    print("\nSummary:")
    print(f"  [{'ok' if len(fixes)==3 else 'XX'}] all three levers surface when all are missing")
    print(f"  [{'ok' if spread < 2.2 else '~~'}] fix impacts are comparable (spread {spread:.2f}x, target < ~2.2x)")
    print(f"  [{'ok' if distinct >= 2 else '~~'}] top fix varies by listing (distinct={distinct})")
    print("\nNote: a listing missing *everything* can still rank size chart first — that's"
          "\ncorrect, it remains the single biggest real driver. The rebalance makes the"
          "\nother fixes comparable and lets cohort effects reorder the top for many listings.")


if __name__ == "__main__":
    main()
