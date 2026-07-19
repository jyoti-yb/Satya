"""
Phase-4 check for the gated vision-LLM explainer. Run with the offline stand-in:
  SATYA_VISION_LLM_BACKEND=template SATYA_OCR_BACKEND=planted python scripts/e2e_vision.py
(template is deterministic + offline; the real path is SATYA_VISION_LLM_BACKEND=groq,
which reuses the Groq key and calls Llama 4 Scout.)

Asserts:
  1. GATING — no explanation when nothing is wrong (no findings + low risk); explanation
     when a finding exists (trigger=finding) or when risk is high (trigger=high_risk);
     nothing at all when the backend is off.
  2. OUTPUT — the explanation carries a concrete issue + fix, and is cached per situation.
  3. PIPELINE — a real OCR contradiction surfaces an explanation on the status payload.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.config import settings
from app.db import pool, jobs, listings
from app.services import analysis, images
from app.capabilities import vision_explain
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


def main():
    assert settings.vision_llm_backend != "off", "run with SATYA_VISION_LLM_BACKEND=template (or groq)"
    pool.init_db()
    attrs = {"category": "kurti", "gender": "women", "primary_color": "black", "fabric": "rayon", "price": 650}
    fab_finding = [{"attribute": "fabric", "stated": "rayon", "observed": "cotton", "source": "ocr"}]

    # 1) gating
    assert vision_explain.maybe_explain(None, attrs, [], 0.1) is None, "no image -> no explanation"
    assert vision_explain.maybe_explain(["ref"], attrs, [], 0.1) is None, "clean + low risk -> no explanation"
    print("OK  gate stays shut when nothing is wrong (no findings, low risk)")

    e = vision_explain.maybe_explain(["ref"], attrs, fab_finding, 0.1)
    assert e and e["issue"] and e["fix"] and e["trigger"] == "finding", "finding must trigger an explanation"
    print(f"OK  a finding triggers the explainer (trigger=finding, source={e['source']})")
    print(f"    issue: {e['issue']}")
    print(f"    fix:   {e['fix']}")

    e2 = vision_explain.maybe_explain(["ref2"], attrs, [], 0.90)
    assert e2 and e2["trigger"] == "high_risk", "high risk must trigger even without a finding"
    print("OK  high risk triggers the explainer even with no specific finding (trigger=high_risk)")

    assert vision_explain.maybe_explain(["ref"], attrs, fab_finding, 0.1) is e, "should be cached per situation"
    print("OK  explanation cached per (image, findings, risk-band)")

    settings.vision_llm_backend = "off"
    assert vision_explain.maybe_explain(["ref9"], attrs, fab_finding, 0.9) is None, "off must return nothing"
    settings.vision_llm_backend = "template"
    print("OK  backend=off returns nothing (fully gated)")

    # 3) pipeline: OCR fabric contradiction -> explanation on the status payload
    img = b"\x89PNG\r\n\x1a\n" + b"SATYA_OCR:100% COTTON|\xe2\x82\xb9499\n" + b"px" * 20
    ref = images.save_bytes(img)
    sku = "VIS-KUR-1"
    analysis.save_and_enqueue(sku, "seller_fatima", {**attrs, "image_refs": [ref], "title": "black rayon kurti",
                              "fabric_stated": True, "size_chart_complete": True, "color_specificity": 2},
                              lang="en", state="live")
    drain()
    st = analysis.status(sku)
    exp = st.get("explanation")
    assert exp and exp.get("fix") and exp.get("trigger") == "finding", "pipeline should attach an explanation"
    print(f"OK  pipeline attaches explanation to status (source={exp['source']}, trigger={exp['trigger']})")
    print(f"    issue: {exp['issue']}")
    print(f"    fix:   {exp['fix']}")


if __name__ == "__main__":
    main()
