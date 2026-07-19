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
