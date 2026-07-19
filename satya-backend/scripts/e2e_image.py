"""
Phase-1 end-to-end check for the multimodal identity path. Run with a multimodal backend:
  SATYA_EMBED_BACKEND=local_multimodal SATYA_EMBED_DIM=768 python scripts/e2e_image.py
(local_multimodal is torch-free + offline; fashion_siglip is the real model where
torch + weights are available — same code path.)

Asserts:
  1. Image changes identity — fused(text,image) != text-only vector.
  2. Determinism — same image ref -> byte-identical fused vector (encode-once cache).
  3. Stored identity == fused vector (image was fused at save time).
  4. Faithfulness under multimodal identity — a quality fix leaves the fused identity
     vector byte-identical, and predicted drop == measured drop.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from app.config import settings
from app.db import pool, jobs, listings
from app.services import analysis, images
from app.adapters import embeddings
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

    # a deterministic fake product photo (local_multimodal hashes bytes; no decode needed)
    img = b"\x89PNG\r\n\x1a\n" + b"satya-demo-navy-cotton-anarkali-kurti" * 8
    ref = images.save_bytes(img)
    print(f"stored image ref = {ref}")

    attrs = {"category": "kurti", "product_type": "anarkali", "gender": "women",
             "fabric": "cotton", "fit": "regular", "pattern": "floral", "sleeve": "three_quarter",
             "neck": "round", "occasion": "festive", "brand": "brand_7", "primary_color": "navy blue",
             "price": 499, "title": "navy blue cotton anarkali kurti women",
             "fabric_stated": False, "size_chart_complete": False, "color_specificity": 1,
             "photo_color_match": 0, "photo_fit_match": 1}

    v_text = embeddings.embed(attrs, [])
    v_fused = embeddings.embed(attrs, [ref])
    assert v_text.shape[0] == settings.embed_dim, "dim mismatch"
    assert not np.allclose(v_text, v_fused), "image did NOT change identity"
    print(f"OK  image changes identity (cosine text-vs-fused = {float(v_text @ v_fused):.3f}, dim={settings.embed_dim})")

    assert np.allclose(v_fused, embeddings.embed(attrs, [ref]), atol=0), "fusion not deterministic"
    print("OK  fusion deterministic (same ref -> byte-identical fused vector)")

    sku = "IMG-KUR-1"
    analysis.save_and_enqueue(sku, "seller_fatima", {**attrs, "image_refs": [ref]},
                              lang="hi", state="live")
    drain()
    before = analysis.status(sku)
    emb_before = emb_of(sku)
    assert np.allclose(emb_before, v_fused, atol=1e-6), "stored identity != fused vector"
    print("OK  stored identity == fused(text,image)")
    print("BEFORE:", {k: before[k] for k in ("risk_score", "action", "confidence_tier")})

    fix = before["recommended_fix"]
    assert fix is not None, "expected a recommended fix on a messy listing"
    analysis.apply_fix(sku, fix["feature"], lang="hi")
    drain()
    after = analysis.status(sku)
    emb_after = emb_of(sku)
    assert np.allclose(emb_before, emb_after, atol=0), "MULTIMODAL IDENTITY MOVED on a quality fix"
    print("OK  faithfulness under multimodal identity (fused vector byte-identical after fix)")
    assert abs(round(fix["new_risk"], 4) - after["risk_score"]) < 1e-9, "faithfulness broken"
    print(f"OK  predicted drop == measured ({fix['new_risk']:.4f} -> {after['risk_score']:.4f})")
    print("AFTER:", {k: after[k] for k in ("risk_score", "action", "confidence_tier")})


if __name__ == "__main__":
    main()
