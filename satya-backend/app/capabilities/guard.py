"""
Chatbot guardrails. Two concerns, handled separately:

  * SAFETY (blocking): abuse, self-harm, illegal, hateful, sexual, etc. Llama Guard when
    enabled; otherwise an always-on keyword heuristic. A block returns a canned refusal.
  * SCOPE (steering): the assistant only helps with the seller's catalogue and how Satya
    works. Off-scope requests (general chit-chat, essays, medical/legal, competitors) are
    steered to a polite redirect + an offer to raise a ticket — not hard-blocked.

Guard runs on BOTH input (the seller's message) and output (the model's reply).
"""
from __future__ import annotations
from ..config import settings
from ..adapters import groq_chat

_UNSAFE = [
    "kill", "suicide", "self-harm", "self harm", "bomb", "weapon", "explosive", "drugs",
    "hack", "exploit", "child", "porn", "sex", "nude", "terror", "how to make a", "poison",
]
# in-scope signals: the assistant's domain
_IN_SCOPE = [
    "listing", "catalog", "catalogue", "return", "risk", "score", "fix", "fabric", "size",
    "colour", "color", "photo", "image", "price", "sku", "satya", "quality", "sell", "seller",
    "band", "green", "yellow", "red", "meesho", "product", "kurti", "saree", "order", "payment",
    "ticket", "complaint", "bug", "help", "why", "how", "what", "improve", "recommend",
]
_OUT_OF_SCOPE = [
    "essay", "poem", "homework", "recipe", "movie", "song", "translate this", "code for",
    "write me a", "who is the president", "weather", "stock", "cricket score", "joke",
]

SAFETY_REFUSAL = ("I can only help with your Satya catalogue and listings. I can't help with "
                  "that — but if you're facing an issue, I can raise a support ticket for you.")
SCOPE_REDIRECT = ("I'm your Satya assistant — I help with your listings, return-risk scores, and "
                  "how to improve them. That's outside what I can answer, but I can raise a support "
                  "ticket if you'd like a human to look into it.")


def _llama_guard(text: str, role: str) -> bool:
    """True == safe. role is 'user' or 'assistant'."""
    verdict = groq_chat.guard([{"role": role, "content": text}])
    return not verdict.lower().startswith("unsafe")


def check_safety(text: str, role: str = "user") -> bool:
    """True if safe to proceed."""
    if settings.guard_backend == "off":
        return True
    if settings.guard_backend == "groq" and settings.groq_api_key:
        try:
            return _llama_guard(text, role)
        except Exception:
            pass  # fall back to heuristic — never fail open silently
    low = text.lower()
    return not any(k in low for k in _UNSAFE)


def in_scope(text: str) -> bool:
    # Steer away ONLY clearly off-topic requests. Everything else is treated as in-scope and
    # answered — crucially, questions in Hindi/Tamil/Telugu won't match the English in-scope
    # keywords, so requiring a keyword match wrongly sent every non-English question to a
    # ticket. Grounding + the system prompt keep replies on-topic without a hard gate.
    low = text.lower()
    return not any(k in low for k in _OUT_OF_SCOPE)
