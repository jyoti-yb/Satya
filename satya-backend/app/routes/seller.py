"""
Seller-facing routes. The write path saves instantly and enqueues; the read path
returns precomputed scores. No route here runs a model on the request thread
(except voice transcription, which is the seller waiting on their own action, not
the publish path).
"""
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from ..auth import require_seller
from ..schemas import ListingIn, AcceptIn, AnswerIn
from ..services import analysis, images
from ..db import listings
from ..adapters import whisper

router = APIRouter(tags=["seller"])


@router.post("/listing/image")
async def upload_image(files: list[UploadFile] = File(...), user=Depends(require_seller)):
    """Upload one or more product images; returns content-addressed refs to pass in the
    `image_refs` field of /listing/analyze. Storing before analyze lets the identity
    embedding fuse the image at save time. Idempotent by content (same bytes -> same ref)."""
    refs = []
    for f in files:
        data = await f.read()
        if not data:
            raise HTTPException(400, f"empty file: {f.filename}")
        refs.append(images.save_bytes(data))
    return {"image_refs": refs}


@router.post("/listing/create")
def create_listing(body: ListingIn, user=Depends(require_seller)):
    data = body.model_dump()
    lang = data.pop("lang", None) or user["lang"]          # seller's chosen language wins
    return analysis.save_and_enqueue(
        body.sku_id, user["username"], data, lang=lang, state="draft")


@router.post("/listing/analyze")
def analyze_listing(body: ListingIn, user=Depends(require_seller)):
    """Save (live) + enqueue. Returns immediately; poll /listing/{sku}/status or
    subscribe to /listing/{sku}/stream for the result."""
    data = body.model_dump()
    lang = data.pop("lang", None) or user["lang"]          # seller's chosen language wins
    return analysis.save_and_enqueue(
        body.sku_id, user["username"], data, lang=lang, state="live")


@router.get("/listing/{sku_id}/status")
def listing_status(sku_id: str, user=Depends(require_seller)):
    return analysis.status(sku_id)


@router.get("/risk/sku/{sku_id}")
def risk_sku(sku_id: str, user=Depends(require_seller)):
    """Checkout/seller read — never blocks, never 404s for a known SKU."""
    return analysis.status(sku_id)


@router.post("/recommendation/accept")
def accept_recommendation(body: AcceptIn, user=Depends(require_seller)):
    res = analysis.apply_fix(body.sku_id, body.feature, lang=(body.lang or user["lang"]))
    if res.get("known") is False:
        raise HTTPException(404, "unknown sku")
    return res


@router.post("/clarification/answer")
def answer_clarification(body: AnswerIn, user=Depends(require_seller)):
    res = analysis.answer_clarification(body.sku_id, body.attribute, body.value, lang=(body.lang or user["lang"]))
    if res.get("known") is False:
        raise HTTPException(404, "unknown sku")
    return res


@router.get("/catalog/health")
def catalog_health(user=Depends(require_seller)):
    rows = listings.by_seller(user["username"])
    scored = [r for r in rows if r["score"] is not None]
    avg = sum(r["score"] for r in scored) / len(scored) if scored else 0.0
    out = [{
        "sku_id": r["sku_id"],
        "title": (r["attributes"] or {}).get("title") or r["sku_id"],
        "category": r["category"],
        "state": r["state"],
        "score": r["score"],
        "confidence_tier": r["confidence_tier"],
        "action": r["action"],
        "return_count": r["return_count"],
        "updating": bool(r["stale_flag"]),
    } for r in rows]
    return {"listings": out, "avg_risk": round(avg, 4), "count": len(rows)}


@router.post("/voice/transcribe")
async def voice_transcribe(file: UploadFile = File(...), language: str = Form("hi"),
                           user=Depends(require_seller)):
    """Voice -> text via Groq Whisper (local fallback). Off the publish path — the
    seller is waiting on their own recording, not on the listing going live."""
    audio = await file.read()
    return whisper.transcribe(audio, filename=file.filename or "note.m4a", language=language)