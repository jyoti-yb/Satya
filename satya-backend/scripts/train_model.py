"""
Offline training. Read every synthetic listing (attributes + identity embedding +
outcome) from Postgres, build risk-feature vectors — neighbour features come from a
COHORT-filtered cosine kNN (same category + same gender) using the SAME selector as
inference (app.ml.neighbors.select), so there is no train/inference skew — train
LightGBM, hold out a calibration split for conformal, serialise model.txt + conformal.json.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import lightgbm as lgb
from sklearn.metrics import roc_auc_score
from app import config
from app.db import pool
from app.ml import features, conformal, neighbors


def _load_rows():
    with pool.conn() as c:
        rows = c.execute(
            "SELECT sku_id, category, gender, price_band, attributes, embedding, outcome "
            "FROM listings WHERE outcome IS NOT NULL AND embedding IS NOT NULL"
        ).fetchall()
        priors = {r["category"]: r for r in c.execute("SELECT * FROM category_priors").fetchall()}
    return rows, priors


def _tier_mask(rows, i, tier, cats, genders, fabrics):
    """Same tiered cohort filter as inference (app/db/vectors.py), in numpy."""
    r = rows[i]
    m = np.ones(len(rows), dtype=bool)
    if "category" in tier:
        m &= (cats == r["category"])
    if "gender" in tier:
        m &= (genders == r["gender"])
    if "fabric" in tier:
        m &= (fabrics == (r["attributes"].get("fabric") or ""))
    m[i] = False
    return m


def _build_dataset():
    rows, priors = _load_rows()
    embs = np.array([pool.to_np(r["embedding"]) for r in rows])
    outcomes = np.array([r["outcome"] for r in rows], dtype=np.float64)
    cats = np.array([r["category"] for r in rows])
    genders = np.array([r["gender"] for r in rows])
    fabrics = np.array([(r["attributes"].get("fabric") or "") for r in rows])
    bands = np.array([r["price_band"] for r in rows])
    norms = np.linalg.norm(embs, axis=1, keepdims=True); norms[norms == 0] = 1
    embn = embs / norms

    X, y = [], []
    for i, r in enumerate(rows):
        a = r["attributes"]
        # tiered cohort: category+gender+fabric, relaxing when too thin (mirrors inference)
        nb = {"return_rate": config.BASE_RATE}
        for tier in config.COHORT_TIERS:
            idxs = np.where(_tier_mask(rows, i, tier, cats, genders, fabrics))[0]
            if len(idxs) >= config.MIN_COHORT or tier is config.COHORT_TIERS[-1]:
                if len(idxs):
                    sims = embn[idxs] @ embn[i]
                    order = idxs[np.argsort(-sims)][:config.NEIGHBOR_POOL]
                    cands = [{"sku_id": rows[j]["sku_id"], "outcome": outcomes[j],
                              "price_band": int(bands[j]), "sim": float(embn[j] @ embn[i])} for j in order]
                    nb = neighbors.select(cands, int(r["price_band"]))
                break
        pr = priors.get(r["category"])
        prior = {"baseline": pr["baseline"], "outcome_count": pr["outcome_count"]} if pr else {}
        sc = {"color_match": a.get("photo_color_match", 1), "fit_match": a.get("photo_fit_match", 1)}
        vec = features.build_vector(a, self_consistency=sc, neighbor_stats=nb, prior=prior)
        X.append(vec); y.append(int(r["outcome"]))
    return np.array(X), np.array(y)


def train():
    X, y = _build_dataset()
    n = len(y)
    rng = np.random.default_rng(config.SYNTH_SEED)
    perm = rng.permutation(n)
    n_cal = min(600, n // 4)
    cal_idx, tr_idx = perm[:n_cal], perm[n_cal:]

    dtrain = lgb.Dataset(X[tr_idx], label=y[tr_idx], feature_name=config.FEATURE_NAMES)
    params = {"objective": "binary", "metric": "auc", "num_leaves": 15, "learning_rate": 0.05,
              "min_child_samples": 30, "verbose": -1, "feature_pre_filter": False}
    booster = lgb.train(params, dtrain, num_boost_round=180)
    from pathlib import Path
    Path(config.settings.model_path).parent.mkdir(parents=True, exist_ok=True)
    booster.save_model(config.settings.model_path)

    p_cal = booster.predict(X[cal_idx])
    q = conformal.calibrate(y[cal_idx], p_cal)
    auc = roc_auc_score(y[cal_idx], p_cal)
    print(f"[train] fit={len(tr_idx)} cal={len(cal_idx)} | cal AUC={auc:.3f} | "
          f"conformal q={q:.3f} | return rate={y.mean():.3f}")
    return {"auc": float(auc), "q": float(q)}


if __name__ == "__main__":
    train()
