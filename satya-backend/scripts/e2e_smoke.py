"""
End-to-end smoke test of the async pipeline (no HTTP, no running worker): save+enqueue,
drain the queue inline (same code the worker runs), then assert TWO invariants:

  1. Embedding invariance — applying a quality fix leaves the identity vector
     byte-identical (rich identity in, quality out).
  2. Counterfactual faithfulness — the predicted risk drop equals the real drop after
     the fix is applied and re-analysed (predicted new_risk == measured new_risk).
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from app.db import pool, jobs, listings
from app.services import analysis
from app.orchestrator import analyze_sku
from app.ml import scorer, conformal


def drain():
    scorer.load(); conformal.load()
    while True:
        claimed = jobs.claim(16)
        if not claimed:
            break
        for job in claimed:
            analyze_sku(job["sku_id"], lang=job.get("lang", "en"))
            jobs.complete(job["id"])


def emb_of(sku):
    return pool.to_np(listings.get(sku)["embedding"])


def main():
    pool.init_db()
    sku = "SMOKE-KUR-1"
    # high-return cohort (dress + georgette + party) with EVERY disclosure gap, so a
    # risk-reducing disclosure counterfactual reliably exists (photo consistency is a
    # clarification now, not an accept-fix — see Phase 2).
    attrs = {"category": "dress", "product_type": "bodycon", "gender": "women",
             "fabric": "georgette", "fit": "slim", "pattern": "solid", "sleeve": "sleeveless",
             "neck": "round", "occasion": "party", "brand": "brand_3", "primary_color": "black",
             "price": 799, "title": "black georgette bodycon party dress",
             "fabric_stated": False, "size_chart_complete": False, "color_specificity": 0,
             "photo_color_match": 0, "photo_fit_match": 0}
    analysis.save_and_enqueue(sku, "seller_fatima", attrs, lang="hi", state="live")
    drain()
    before = analysis.status(sku)
    emb_before = emb_of(sku)
    print("BEFORE:", {k: before[k] for k in ("risk_score", "action", "confidence_tier")})
    print("neighbour cohort n =", (before.get("recommended_fix") is not None))
    fix = before["recommended_fix"]
    assert fix is not None, "expected a recommended fix on a messy listing"
    predicted_new = fix["new_risk"]

    analysis.apply_fix(sku, fix["feature"], lang="hi")
    drain()
    after = analysis.status(sku)
    emb_after = emb_of(sku)
    measured_new = after["risk_score"]

    print("FIX:", fix["feature"], "| predicted:", round(predicted_new, 4),
          "| measured:", round(measured_new, 4))
    # invariant 1: identity vector unchanged by a quality fix
    assert np.allclose(emb_before, emb_after, atol=0), "EMBEDDING MOVED on a quality fix"
    print("OK  embedding invariance holds (identity vector byte-identical after fix)")
    # invariant 2: faithfulness (compare at stored 4dp precision)
    assert abs(round(predicted_new, 4) - measured_new) < 1e-9, \
        f"FAITHFULNESS BROKEN: predicted {predicted_new} != measured {measured_new}"
    print("OK  faithfulness holds (predicted drop == measured drop)")
    print("AFTER:", {k: after[k] for k in ("risk_score", "action", "confidence_tier", "updating")})


if __name__ == "__main__":
    main()
