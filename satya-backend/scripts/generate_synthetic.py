"""
Grounded synthetic data generator with RICH IDENTITY.

Each product gets a structured identity (category, product_type, gender, fabric, fit,
pattern, sleeve, neck, occasion, brand, primary_color, price) AND independent
quality/disclosure signals (fabric_stated, size_chart_complete, color_specificity,
photo consistency). Return probability is driven by BOTH:
  * identity cohort effects — fabric type (rayon/georgette return more), category,
    occasion — which flow through neighbour_return_rate because fabric/etc. are in
    the identity embedding, so same-fabric products cluster; and
  * fixable quality gaps — missing size chart, undisclosed fabric, vague colour, photo
    mismatch — which the counterfactual can flip.
This is what makes neighbour transfer meaningful (cohort risk) AND the counterfactual
meaningful (quality levers), while keeping the two cleanly separated.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from psycopg.types.json import Jsonb
from app import config
from app.db import pool
from app.adapters import embeddings
from app.ml import features as F

RNG = np.random.default_rng(config.SYNTH_SEED)

INTERCEPT = -2.5
# quality/consistency deltas (the fixable levers).
# Rebalanced: the three EDITABLE levers (size / fabric-disclosure / colour) are kept
# closer together so the counterfactual's ranked fixes have comparable, non-lopsided
# impact and the top fix can vary by listing/cohort — instead of size chart dominating
# every ranking. Size stays the strongest lever because a missing size chart is the
# single biggest real driver of fit-based returns; fabric and colour are now within
# striking distance rather than 2-3x smaller. Photo-consistency weights (not editable
# by the counterfactual) are unchanged.
W_SIZE, W_FABRIC_DISC, W_COLORVAGUE, W_COLORMATCH, W_FITMATCH = 0.70, 0.55, 0.45, 0.60, 0.90
CATEGORY_EFFECT = {"kurti": 0.10, "saree": 0.25, "tshirt": -0.15, "jeans": 0.05,
                   "dress": 0.30, "kids_wear": -0.10, "footwear": 0.15, "accessories": -0.20}
OCCASION_EFFECT = {"party": 0.15, "festive": 0.10, "office": 0.0, "casual": -0.05, "daily": -0.05}


def _pick(seq):
    return seq[RNG.integers(0, len(seq))]


def _sample(i: int) -> dict:
    category = config.CATEGORIES[RNG.integers(0, config.N_CATEGORIES)]
    product_type = _pick(config.PRODUCT_TYPES[category])
    gender = config.GENDERS[category]
    fabric = _pick(config.FABRICS)
    fit = _pick(config.FITS)
    pattern = _pick(config.PATTERNS)
    sleeve = _pick(config.SLEEVES)
    neck = _pick(config.NECKS)
    occasion = _pick(config.OCCASIONS)
    primary_color = _pick(config.COLORS)
    brand = f"brand_{RNG.integers(0, 40)}"
    price = float(np.round(RNG.lognormal(mean=5.6, sigma=0.6)))
    title = f"{primary_color} {fabric} {product_type} {category} {gender}"

    # quality / disclosure — independent of identity values
    fabric_stated = bool(RNG.random() < 0.6)
    size_ok = bool(RNG.random() < 0.5)
    r = RNG.random()
    color_specificity = 2 if r < 0.45 else (1 if r < 0.8 else 0)   # specific / vague / missing
    photo_color_match = int(RNG.random() < 0.85)
    photo_fit_match = int(RNG.random() < 0.80)

    return {"sku_id": f"SYN{i:05d}", "category": category, "product_type": product_type,
            "gender": gender, "fabric": fabric, "fit": fit, "pattern": pattern, "sleeve": sleeve,
            "neck": neck, "occasion": occasion, "brand": brand, "primary_color": primary_color,
            "price": price, "title": title,
            "fabric_stated": fabric_stated, "size_chart_complete": size_ok,
            "color_specificity": color_specificity,
            "photo_color_match": photo_color_match, "photo_fit_match": photo_fit_match,
            "seller_id": "synthetic", "state": "live"}


def _return_prob(a: dict) -> float:
    logit = INTERCEPT
    # identity cohort effects
    logit += config.FABRIC_RETURN_EFFECT.get(a["fabric"], 0.0)
    logit += CATEGORY_EFFECT[a["category"]]
    logit += OCCASION_EFFECT.get(a["occasion"], 0.0)
    # fixable quality gaps
    logit += W_SIZE * (0 if a["size_chart_complete"] else 1)
    logit += W_FABRIC_DISC * (0 if a["fabric_stated"] else 1)
    logit += W_COLORVAGUE * (0 if a["color_specificity"] == 2 else (0.5 if a["color_specificity"] == 1 else 1))
    logit += W_COLORMATCH * (0 if a["photo_color_match"] else 1)
    logit += W_FITMATCH * (0 if a["photo_fit_match"] else 1)
    logit += RNG.normal(0, config.SYNTH_NOISE)
    return 1.0 / (1.0 + np.exp(-logit))


def training_signature() -> str:
    """Stable short hash of everything that determines the trained model's behaviour:
    the synthetic label weights, cohort effects, sampling params and the feature layout.
    bootstrap persists this next to the model artifact; when it changes (e.g. the lever
    weights are rebalanced), the next deploy auto-retrains — otherwise it's a no-op."""
    import hashlib, json
    payload = {
        "weights": [W_SIZE, W_FABRIC_DISC, W_COLORVAGUE, W_COLORMATCH, W_FITMATCH],
        "intercept": INTERCEPT,
        "category_effect": CATEGORY_EFFECT,
        "occasion_effect": OCCASION_EFFECT,
        "fabric_return_effect": config.FABRIC_RETURN_EFFECT,
        "synth": [config.SYNTH_N, config.SYNTH_SEED, config.SYNTH_NOISE],
        "features": config.FEATURE_NAMES,
    }
    blob = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def generate(n: int = config.SYNTH_N) -> dict:
    returns_by_cat = {c: [0, 0] for c in config.CATEGORIES}
    rows = []
    for i in range(n):
        a = _sample(i)
        outcome = int(RNG.random() < _return_prob(a))
        emb = embeddings.embed(a)
        rows.append((a["sku_id"], "synthetic", "live", a["category"], a["gender"], a["product_type"],
                     F.encode_price_band(a["price"]), Jsonb(a), np.asarray(emb, dtype=np.float32),
                     float(outcome)))
        returns_by_cat[a["category"]][0 if outcome else 1] += 1

    with pool.conn() as c:
        with c.cursor() as cur:
            cur.executemany(
                "INSERT INTO listings(sku_id, seller_id, state, category, gender, product_type, "
                "price_band, attributes, embedding, outcome) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (sku_id) DO NOTHING",
                rows,
            )
        for cat, (ret, keep) in returns_by_cat.items():
            alpha = config.PRIOR_ALPHA + ret
            beta = config.PRIOR_BETA + keep
            c.execute(
                "INSERT INTO category_priors(category, version, alpha, beta, outcome_count, baseline) "
                "VALUES (%s,1,%s,%s,%s,%s) ON CONFLICT (category) DO UPDATE SET "
                "alpha=EXCLUDED.alpha, beta=EXCLUDED.beta, outcome_count=EXCLUDED.outcome_count, "
                "baseline=EXCLUDED.baseline",
                (cat, alpha, beta, ret + keep, alpha / (alpha + beta)),
            )
    total_ret = sum(v[0] for v in returns_by_cat.values())
    return {"listings": n, "overall_return_rate": round(total_ret / n, 3)}


if __name__ == "__main__":
    pool.init_db()
    print("[synthetic]", generate())