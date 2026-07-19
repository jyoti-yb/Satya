"""
Phase-3 end-to-end check for OCR contradiction detection. Run with OCR on:
  SATYA_OCR_BACKEND=planted python scripts/e2e_ocr.py
(planted reads a "SATYA_OCR:...|...\\n" marker from the test image; the real path is
SATYA_OCR_BACKEND=easyocr. OCR is independent of the embedding backend.)

Asserts:
  1. On-image text that contradicts the stated fabric AND price yields two findings and
     fires the highest-priority (fabric) clarification.
  2. False-positive discipline: an image whose text AGREES with the listing yields no finding.
  3. Correcting the fabric (identity) re-embeds and clears the fabric finding; the price
     finding remains and becomes the next clarification; correcting price clears it too.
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


def png(ocr_text: str) -> bytes:
    return b"\x89PNG\r\n\x1a\n" + ("SATYA_OCR:" + ocr_text + "\n").encode("utf-8") + b"pixels" * 10


def emb_of(sku):
    return pool.to_np(listings.get(sku)["embedding"])


def findings_of(sku):
    return analysis.status(sku).get("findings", [])


def main():
    assert settings.ocr_backend != "off", "run with SATYA_OCR_BACKEND=planted (or easyocr)"
    pool.init_db()

    # image text says 100% COTTON and \u20b9499; the seller stated rayon @ \u20b9650 (both contradict)
    ref = images.save_bytes(png("100% COTTON|\u20b9499|FREE SIZE"))
    attrs = {"category": "kurti", "gender": "women", "product_type": "anarkali",
             "fabric": "rayon", "pattern": "solid", "occasion": "festive",
             "primary_color": "black", "price": 650, "title": "black rayon kurti",
             "image_refs": [ref], "fabric_stated": True, "size_chart_complete": True,
             "color_specificity": 2, "photo_color_match": 1, "photo_fit_match": 1}
    sku = "OCR-KUR-1"
    analysis.save_and_enqueue(sku, "seller_fatima", attrs, lang="en", state="live")
    drain()

    f = findings_of(sku)
    print("findings:", f)
    attrs_found = {x["attribute"] for x in f}
    assert "fabric" in attrs_found, "expected an OCR fabric contradiction (cotton vs rayon)"
    assert "price" in attrs_found, "expected an OCR price contradiction (499 vs 650)"
    print("OK  OCR caught fabric (cotton vs rayon) AND price (\u20b9499 vs \u20b9650) contradictions")
    clar = analysis.status(sku)["clarification"]
    assert clar and clar["attribute"] == "fabric" and clar["kind"] == "mismatch", "expected fabric clarification first"
    print(f"OK  highest-priority clarification is fabric (source={clar.get('source')})")

    # false-positive discipline: an agreeing image -> no findings
    ref_ok = images.save_bytes(png("100% RAYON|\u20b9650"))
    attrs_ok = {**attrs, "image_refs": [ref_ok], "title": "black rayon kurti ok"}
    analysis.save_and_enqueue("OCR-OK-1", "seller_fatima", attrs_ok, lang="en", state="live")
    drain()
    assert findings_of("OCR-OK-1") == [], "agreeing image must not produce a finding"
    print("OK  false-positive discipline: agreeing on-image text -> no finding")

    # correct the fabric (identity) -> re-embed -> fabric clears, price remains
    emb_before = emb_of(sku)
    analysis.answer_clarification(sku, "fabric", "cotton", lang="en")
    drain()
    emb_after = emb_of(sku)
    f2 = findings_of(sku)
    assert not np.allclose(emb_before, emb_after), "fabric correction should re-embed (identity)"
    assert not any(x["attribute"] == "fabric" for x in f2), "fabric finding should clear"
    assert any(x["attribute"] == "price" for x in f2), "price finding should remain"
    print("OK  fabric corrected -> re-embedded, fabric cleared, price finding remains")
    clar2 = analysis.status(sku)["clarification"]
    assert clar2 and clar2["attribute"] == "price", "price should now be the clarification"
    print("OK  next clarification is price")

    # correct the price -> clears
    analysis.answer_clarification(sku, "price", 499, lang="en")
    drain()
    assert findings_of(sku) == [], "all contradictions resolved"
    print("OK  price corrected -> all contradictions resolved")


if __name__ == "__main__":
    main()
