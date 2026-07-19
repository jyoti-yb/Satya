"""
Groq text endpoints over the OpenAI-compatible API (same key/base as Whisper + vision).
Used by the chatbot (chat completions) and by the guard (Llama Guard safety classify).
Both raise on failure so callers can fall back to offline stand-ins.
"""
from __future__ import annotations
import httpx
from ..config import settings


def chat(messages: list[dict], max_tokens: int = 400, temperature: float = 0.3) -> str:
    url = f"{settings.groq_base_url}/chat/completions"
    headers = {"Authorization": f"Bearer {settings.groq_api_key}", "Content-Type": "application/json"}
    payload = {"model": settings.groq_chat_model, "messages": messages,
               "max_tokens": max_tokens, "temperature": temperature}
    r = httpx.post(url, json=payload, headers=headers, timeout=60.0)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"].strip()


def guard(messages: list[dict]) -> str:
    """Llama Guard returns 'safe' or 'unsafe\\n<category codes>'. Returns the raw text."""
    url = f"{settings.groq_base_url}/chat/completions"
    headers = {"Authorization": f"Bearer {settings.groq_api_key}", "Content-Type": "application/json"}
    payload = {"model": settings.groq_guard_model, "messages": messages, "max_tokens": 20, "temperature": 0}
    r = httpx.post(url, json=payload, headers=headers, timeout=30.0)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"].strip()
