"""
The CI orchestrator — runs INSIDE THE WORKER, never on a seller request.

Given a SKU, load its attributes + stored identity embedding, run the four
capabilities, apply the decision policy, compute SHAP, and persist the score +
diagnosis (which fires the NOTIFY that pushes the result to the seller).

  load listing -> neighbour(kNN) + self_consistency -> build_vector -> predict
              -> conformal confidence -> counterfactual fix -> clarify (info gap)
              -> decision policy -> persist (-> NOTIFY -> SSE)
"""
import numpy as np
from . import config
from .db import listings, scores, priors
from .capabilities import neighbor, consistency, ocr_consistency, counterfactual, clarify, vision_explain
from .ml import features, scorer, conformal


def analyze_sku(sku_id: str, lang: str = "en") -> dict:
    row = listings.get(sku_id)
    if row is None:
        raise ValueError(f"unknown sku {sku_id}")
    attrs = row["attributes"]
    emb = row["embedding"]
    category = row["category"]
    gender = row["gender"]
    image_refs = row.get("image_refs")

    nb = neighbor.neighbor_stats(emb, category, gender, price=attrs.get("price"), attrs=attrs, exclude_sku=sku_id)
    sc = consistency.verify(image_refs, attrs)             # image<->text zero-shot (grounds color_match)
    ocr_res = ocr_consistency.check(image_refs, attrs)     # OCR text vs stated fabric/price
    findings = sc.get("findings", []) + ocr_res.get("findings", [])
    prior = priors.get(category)

    vec = features.build_vector(attrs, self_consistency=sc, neighbor_stats=nb, prior=prior)
    risk = scorer.predict(vec)
    conf = conformal.confidence(risk)
    fixes = counterfactual.ranked_fixes(vec, risk, k=3)
    fix = fixes[0] if fixes else None
    # a verified image<->text contradiction is a more specific ask than a disclosure gap
    question = clarify.from_findings(findings, lang) or clarify.maybe_ask(attrs, risk, lang=lang)
    explanation = vision_explain.maybe_explain(image_refs, attrs, findings, risk, lang)  # gated VLM
    shap = scorer.attribute(vec)

    if question is not None:
        action = "ASK_CLARIFICATION"
    elif risk >= config.RISK_STRONG:
        action = "STRONG_FIX"
    elif risk >= config.RISK_SOFT:
        action = "SUGGEST_FIX"
    else:
        action = "APPROVE"

    result = {
        "sku_id": sku_id,
        "risk": round(float(risk), 4),
        "confidence": round(float(conf), 4),
        "confidence_tier": conformal.tier(conf),
        "action": action,
        "recommended_fix": fix,
        "recommended_fixes": fixes,
        "clarification": question,
        "findings": findings,
        "explanation": explanation,
        "top_drivers": _top_drivers(shap),
        "neighbor_n": nb["n"],
        "neighbor_samples": nb.get("samples", []),
    }
    severity = ("HIGH" if risk >= config.SEVERITY_HIGH else
                "MEDIUM" if risk >= config.RISK_SOFT else "LOW")
    scores.write_result(sku_id, result, shap, severity)
    return result


def _top_drivers(shap: dict, k: int = 3) -> list[dict]:
    ranked = sorted(shap.items(), key=lambda kv: abs(kv[1]), reverse=True)
    return [{"feature": n, "shap": round(v, 4)} for n, v in ranked[:k]]