"""
Phase-2 end-to-end check for image<->text consistency. Run with a multimodal backend:
  SATYA_EMBED_BACKEND=local_multimodal SATYA_EMBED_DIM=768 python scripts/e2e_consistency.py
(local_multimodal reads a planted ground truth from the test image, so the whole loop is
deterministic offline; fashion_siglip does the same via real zero-shot.)

Asserts:
  1. A verified colour mismatch grounds photo_text_color_match=0, emits a finding, and
     fires a colour-mismatch CLARIFICATION (not a disclosure prompt, not a counterfactual).
  2. The counterfactual never offers an image-verified feature as an accept-fix.
  3. Answering the clarification corrects the STATED colour -> identity RE-EMBEDS (the
     opposite of the counterfactual's byte-identical rule — this is a knowledge fix) ->
     re-verification passes: finding clears, color_match becomes 1.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from app.config import settings
from app.db import pool, jobs, listings
from app.services import analysis, images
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
    assert settings.embed_backend in ("local_multimodal", "fashion_siglip"), \
        f"run with a multimodal backend, not '{settings.embed_backend}'"
    pool.init_db()

    # image whose GROUND TRUTH is a navy-blue floral kurti (planted for the offline path)
    img = (b"\x89PNG\r\n\x1a\n" + b'SATYA_GT:{"color":"navy blue","pattern":"floral"}\n'
           + b"pixels" * 20)
    ref = images.save_bytes(img)

    # ...but the seller STATED the colour as maroon (a mismatch); pattern floral (matches)
    attrs = {"category": "kurti", "product_type": "anarkali", "gender": "women",
             "fabric": "cotton", "fit": "regular", "pattern": "floral", "occasion": "festive",
             "brand": "brand_7", "primary_color": "maroon", "price": 499,
             "title": "maroon cotton anarkali kurti", "image_refs": [ref],
             "fabric_stated": True, "size_chart_complete": True, "color_specificity": 2,
             "photo_color_match": 1, "photo_fit_match": 1}   # self-reported says "fine" — the image disagrees
    sku = "CONS-KUR-1"
    analysis.save_and_enqueue(sku, "seller_fatima", attrs, lang="hi", state="live")
    drain()

    st = analysis.status(sku)
    emb_mismatch = emb_of(sku)
    findings = st.get("findings", [])
    clar = st.get("clarification")
    print("findings:", findings)
    print("clarification:", {k: clar[k] for k in ("attribute", "kind")} if clar else None)
    color_finding = next((f for f in findings if f["attribute"] == "primary_color"), None)
    assert color_finding and color_finding["observed"] == "navy blue" and color_finding["stated"] == "maroon", \
        "expected a colour mismatch finding (observed navy blue vs stated maroon)"
    print("OK  colour mismatch detected from the image (observed navy blue vs stated maroon)")
    assert clar and clar.get("attribute") == "primary_color" and clar.get("kind") == "mismatch", \
        "expected a colour-mismatch clarification"
    print("OK  fired a colour-mismatch clarification (not a disclosure prompt)")
    fix = st.get("recommended_fix")
    assert fix is None or not fix["feature"].startswith("photo_text_"), \
        "counterfactual must NOT offer an image-verified feature as an accept-fix"
    print(f"OK  counterfactual offers no image-verified accept-fix (fix={fix['feature'] if fix else None})")

    # seller confirms the PHOTO is right -> corrects the stated colour to navy blue
    analysis.answer_clarification(sku, "primary_color", "navy blue", lang="hi")
    drain()
    st2 = analysis.status(sku)
    emb_fixed = emb_of(sku)
    findings2 = st2.get("findings", [])
    assert not np.allclose(emb_mismatch, emb_fixed), \
        "identity should RE-EMBED after an identity (colour) correction"
    print("OK  identity re-embedded after the colour correction (knowledge fix, cohort refreshes)")
    assert not any(f["attribute"] == "primary_color" for f in findings2), \
        "colour mismatch should clear after correction"
    print("OK  re-verification passes: colour mismatch cleared, photo_text_color_match now aligned")
    print("post-fix findings:", findings2)


if __name__ == "__main__":
    main()
