"""
Vision LLM (Phase 4) — Groq-hosted Llama 4 Scout over the OpenAI-compatible endpoint
(reuses the same key/base_url as the Whisper adapter). Used ONLY by the gated
vision_explain capability (never per image), worker-side, to explain a likely
expectation-mismatch and draft a concrete fix in the seller's language.

describe() returns the raw model text; the capability builds the prompt, parses it, and
handles gating/caching/fallback. Never called when SATYA_VISION_LLM_BACKEND != "groq".
"""
from __future__ import annotations
import base64
import httpx
from ..config import settings


def _data_uri(image_bytes: bytes) -> str:
    b64 = base64.b64encode(image_bytes).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def describe(image_bytes: bytes, prompt: str, max_tokens: int = 200) -> str:
    """Single vision chat completion. Raises on failure (caller falls back)."""
    url = f"{settings.groq_base_url}/chat/completions"
    headers = {"Authorization": f"Bearer {settings.groq_api_key}",
               "Content-Type": "application/json"}
    payload = {
        "model": settings.groq_vision_model,
        "max_tokens": max_tokens,
        "temperature": 0.2,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": _data_uri(image_bytes)}},
            ],
        }],
    }
    r = httpx.post(url, json=payload, headers=headers, timeout=60.0)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"].strip()


def read_attributes(image_bytes: bytes, colors: list[str], patterns: list[str],
                    categories: list[str], listing_text: str, category: str,
                    max_tokens: int = 320) -> dict:
    """Structured vision read used to GROUND the risk features (photo_text_color_match /
    photo_text_fit_match) and emit mismatch findings — not just an explanation string.

    Returns a parsed dict:
      {garment_type, garment_confidence, color, color_confidence, pattern,
       pattern_confidence, fit_consistent, fit_confidence}
    Raises on transport/parse failure so the caller can fall back to self-reported.
    """
    import json, re
    prompt = (
        "You are a fashion-catalogue QA assistant. Look ONLY at the product image and report "
        "what is visibly true. Reply with a SINGLE JSON object, no prose, no markdown fences.\n"
        f"Allowed garment types: {categories}\n"
        f"Allowed colours: {colors}\n"
        f"Allowed patterns: {patterns}\n"
        f'Seller listing text: "{listing_text}"  (listed category: {category})\n'
        "Keys:\n"
        '  "garment_type": closest allowed garment type to what the photo actually shows, '
        'else "unknown"\n'
        '  "garment_confidence": number 0..1\n'
        '  "color": closest allowed colour to the garment\'s dominant colour, else "unknown"\n'
        '  "color_confidence": number 0..1\n'
        '  "pattern": closest allowed pattern, else "unknown"\n'
        '  "pattern_confidence": number 0..1\n'
        '  "fit_consistent": true if the fit/silhouette shown is consistent with the listing '
        'text, false only if it clearly contradicts it\n'
        '  "fit_confidence": number 0..1\n'
        'Respond EXACTLY as: {"garment_type":"","garment_confidence":0,"color":"",'
        '"color_confidence":0,"pattern":"","pattern_confidence":0,"fit_consistent":true,'
        '"fit_confidence":0}'
    )
    raw = describe(image_bytes, prompt, max_tokens=max_tokens).strip()
    raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.MULTILINE).strip()
    m = re.search(r"\{.*\}", raw, flags=re.DOTALL)
    if not m:
        raise ValueError(f"vision read returned no JSON: {raw[:160]}")
    return json.loads(m.group(0))