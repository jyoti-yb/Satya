"""
Grounded, guarded seller assistant. Read-only + escalate-only: it explains the seller's
catalogue and how Satya works, and can raise a support ticket — it never takes actions on
listings itself (that one boundary removes most of the guardrail risk).

Pipeline: input safety -> scope -> ground (catalogue + KB + optional SKU) -> answer
(Groq or offline template) -> output safety -> escalation suggestion.
"""
from __future__ import annotations
import re
from ..config import settings
from ..db import listings
from ..capabilities import guard, kb, triage
from ..adapters import groq_chat
from . import analysis

_PROBLEM = ["not working", "error", "bug", "broken", "problem", "issue", "complaint",
            "can't", "cannot", "failed", "stuck", "wrong", "help me with", "payout", "payment", "refund"]


def _catalogue_summary(seller_id: str) -> str:
    rows = listings.by_seller(seller_id)
    scored = [r for r in rows if r.get("score") is not None]
    if not rows:
        return "The seller has no listings yet."
    avg = sum(r["score"] for r in scored) / len(scored) if scored else 0.0
    risky = sorted(scored, key=lambda r: r["score"], reverse=True)[:3]
    risky_s = "; ".join(f"{(r['attributes'] or {}).get('title', r['sku_id'])} "
                        f"({round(r['score']*100)}% risk)" for r in risky) or "none scored yet"
    return (f"Seller has {len(rows)} listings, average return risk {round(avg*100)}%. "
            f"Highest-risk: {risky_s}.")


def _sku_context(seller_id: str, message: str, sku_id: str | None) -> str:
    ref = sku_id
    if not ref:  # try to spot one of the seller's SKUs mentioned in the message
        for r in listings.by_seller(seller_id):
            if r["sku_id"].lower() in message.lower():
                ref = r["sku_id"]
                break
    if not ref:
        return ""
    s = analysis.status(ref)
    if not s.get("known"):
        return ""
    fix = (s.get("recommended_fix") or {}).get("message")
    finds = ", ".join(f"{f['attribute']} (photo {f['observed']} vs listing {f['stated']})"
                      for f in (s.get("findings") or []))
    return (f"Listing {ref}: return risk {round((s['risk_score'] or 0)*100)}%, action {s.get('action')}. "
            f"{'Suggested fix: ' + fix + '. ' if fix else ''}"
            f"{'Photo/listing mismatches: ' + finds + '.' if finds else ''}")


def _ground(seller_id: str, message: str, sku_id: str | None) -> dict:
    return {"catalogue": _catalogue_summary(seller_id),
            "sku": _sku_context(seller_id, message, sku_id),
            "kb": kb.retrieve(message, 3)}


def _template_reply(message: str, ctx: dict) -> tuple[str, bool]:
    """Deterministic grounded answer (offline default). Returns (reply, grounded?)."""
    low = message.lower()
    parts = []
    # catalogue-intent questions -> lead with the real catalogue summary
    if any(w in low for w in ("how many", "my listing", "catalog", "average", "overall",
                              "worst", "riskiest", "highest", "how are my", "summary")):
        parts.append(ctx["catalogue"])
    if ctx["sku"]:
        parts.append(ctx["sku"])
    if ctx["kb"]:
        parts.append(ctx["kb"][0])
    grounded = bool(parts)
    if not grounded:
        # helpful capability hint instead of a dead end (and no ticket push)
        parts.append("I help with your listings and return-risk scores. Try asking \u201cwhy is this "
                     "listing risky?\u201d, \u201cwhat fix helps most?\u201d, or \u201cwhat does a Red band mean?\u201d "
                     "\u2014 or open a listing and ask me about it directly. For real conversational "
                     "answers in your language, the assistant runs best with the Groq backend enabled.")
    return " ".join(parts), grounded


def _groq_reply(message: str, history: list[dict], ctx: dict, lang: str) -> tuple[str, bool]:
    lang_name = {"en": "English", "hi": "Hindi", "ta": "Tamil", "te": "Telugu"}.get(lang, "English")
    system = (
        "You are Satya's assistant for a Meesho seller. Answer ONLY using the CONTEXT below and "
        "only about the seller's catalogue and how Satya works. If the answer isn't in the context, "
        "say you don't have it and offer to raise a support ticket. Never invent policies or numbers. "
        f"Reply in {lang_name}, friendly and under 80 words.\n\nCONTEXT:\n"
        f"- Catalogue: {ctx['catalogue']}\n"
        f"- Listing: {ctx['sku'] or 'n/a'}\n"
        f"- Satya help: {' | '.join(ctx['kb'])}"
    )
    msgs = [{"role": "system", "content": system}]
    for h in (history or [])[-6:]:
        if h.get("role") in ("user", "assistant") and h.get("content"):
            msgs.append({"role": h["role"], "content": h["content"]})
    msgs.append({"role": "user", "content": message})
    reply = groq_chat.chat(msgs)
    grounded = bool(ctx["sku"] or ctx["kb"])
    return reply, grounded


def answer(seller_id: str, message: str, history: list[dict] | None = None,
           lang: str = "en", sku_id: str | None = None) -> dict:
    message = (message or "").strip()
    if not message:
        return {"reply": "Ask me anything about your listings or return-risk scores.",
                "blocked": None, "can_escalate": False, "suggested_ticket": None}

    # 1) input safety (blocking)
    if not guard.check_safety(message, "user"):
        return _blocked(guard.SAFETY_REFUSAL, "safety", message, seller_id)
    # 2) scope (steering)
    if not guard.in_scope(message):
        return _blocked(guard.SCOPE_REDIRECT, "scope", message, seller_id)

    # 3) ground + 4) answer
    ctx = _ground(seller_id, message, sku_id)
    if settings.chat_backend == "groq" and settings.groq_api_key:
        try:
            reply, grounded = _groq_reply(message, history, ctx, lang)
        except Exception:
            reply, grounded = _template_reply(message, ctx)
    elif settings.chat_backend == "off":
        reply, grounded = ("The assistant is disabled on this server.", False)
    else:
        reply, grounded = _template_reply(message, ctx)

    # 5) output safety
    if not guard.check_safety(reply, "assistant"):
        reply = guard.SAFETY_REFUSAL

    # 6) escalation: ONLY when the seller actually describes a problem (bug/payment/etc.).
    # Previously we also escalated whenever the offline template couldn't ground an answer,
    # which — combined with the scope bug — made ordinary questions (especially in Hindi)
    # push a ticket. A question we can't fully answer is not a support ticket.
    problem = any(k in message.lower() for k in _PROBLEM)
    can_escalate = problem
    suggested = _suggest_ticket(message, seller_id) if can_escalate else None
    return {"reply": reply, "sources": ctx["kb"], "blocked": None,
            "can_escalate": can_escalate, "suggested_ticket": suggested}


def _suggest_ticket(message: str, seller_id: str) -> dict:
    title = re.sub(r"\s+", " ", message)[:70]
    t = triage.classify(title, message)
    return {"title": title, "body": message, "category": t["category"], "severity": t["severity"]}


def _blocked(reply: str, kind: str, message: str, seller_id: str) -> dict:
    return {"reply": reply, "blocked": kind, "sources": [],
            "can_escalate": True, "suggested_ticket": _suggest_ticket(message, seller_id)}
