"""
Gated vision-LLM explainer (Phase 4).

Turns a flagged problem into a human explanation + a drafted fix in the seller's
language — and catches long-tail issues our specific sensors miss (dark/cluttered
photo, wrong item shown, fit/drape off). It is EXPENSIVE and rate-limited, so it runs
ONLY when something already looks wrong:
  * at least one consistency/OCR finding (colour / fabric / price), OR
  * risk >= RISK_STRONG.
Never per image, never on the seller's request thread (worker-side), cached by
(image, findings-signature, high-risk) so re-analysis after a fix re-explains only when
the situation actually changed.

It does NOT change the risk score or identity — it's an explanation/recommendation layer
on top of the structured findings. Backends (SATYA_VISION_LLM_BACKEND): off (default) |
groq (real Llama 4 Scout) | template (offline/test: deterministic text from the findings,
also the graceful fallback if a Groq call fails).
"""
from __future__ import annotations
import json
from .. import config
from ..config import settings
from ..adapters import vision_llm
from ..services import images

_cache: dict[tuple, dict] = {}
_LANG_NAME = {"en": "English", "hi": "Hindi", "ta": "Tamil", "te": "Telugu"}


def _stated(attributes: dict) -> str:
    keys = ["category", "product_type", "gender", "primary_color", "fabric", "pattern", "price"]
    return ", ".join(f"{k}={attributes[k]}" for k in keys if attributes.get(k))


def _findings_str(findings: list[dict]) -> str:
    if not findings:
        return "none detected automatically"
    return "; ".join(f"{f['attribute']}: image shows {f['observed']} but listing says {f['stated']}"
                     for f in findings)


def _prompt(attributes: dict, findings: list[dict], lang: str) -> str:
    language = _LANG_NAME.get(lang, "English")
    return (
        "You are Satya, a Meesho catalogue-quality assistant. Look at the product image and "
        "the seller's listing, and find the single change most likely to reduce returns caused "
        "by the photo not matching what the buyer expects.\n"
        f"Listing says: {_stated(attributes)}.\n"
        f"Automatic checks flagged: {_findings_str(findings)}.\n"
        f'Reply ONLY as compact JSON: {{"issue": "...", "fix": "..."}}. Write both values in '
        f"{language}. Keep each under 24 words, concrete and friendly."
    )


def _parse(raw: str) -> dict | None:
    s = raw.strip()
    i, j = s.find("{"), s.rfind("}")
    if i >= 0 and j > i:
        try:
            d = json.loads(s[i:j + 1])
            if "issue" in d or "fix" in d:
                return {"issue": str(d.get("issue", "")).strip(), "fix": str(d.get("fix", "")).strip()}
        except Exception:
            pass
    return {"issue": s[:200], "fix": ""}          # model didn't return JSON — keep the prose


def _template(attributes: dict, findings: list[dict], lang: str) -> dict:
    """Deterministic explanation from the findings (offline stand-in + Groq fallback).
    Uses the same priority order as the clarification so the two agree."""
    if findings:
        rank = {a: i for i, a in enumerate(config.MISMATCH_PRIORITY)}
        f = sorted(findings, key=lambda x: rank.get(x["attribute"], 99))[0]
        label = {"primary_color": "colour", "fabric": "fabric", "price": "price"}.get(f["attribute"], f["attribute"])
        return {"issue": f"The photo's {label} ({f['observed']}) doesn't match the listing ({f['stated']}), "
                         f"which drives 'not as described' returns.",
                "fix": f"Update the {label} to '{f['observed']}' to match the photo, or upload a photo "
                       f"that matches '{f['stated']}'."}
    return {"issue": "This listing is high-risk but nothing specific was auto-detected — the photo may set "
                     "the wrong expectation (lighting, angle, or styling).",
            "fix": "Add a clear front-facing photo on a plain background and complete the size chart."}


def maybe_explain(image_refs, attributes: dict, findings: list[dict], risk: float,
                  lang: str = "en") -> dict | None:
    backend = settings.vision_llm_backend
    if backend == "off" or not image_refs:
        return None
    triggered = bool(findings) or risk >= config.RISK_STRONG
    if not triggered:
        return None

    key = (image_refs[0], tuple(sorted(f["attribute"] for f in findings)), risk >= config.RISK_STRONG, lang)
    if key in _cache:
        return _cache[key]

    out = None
    if backend == "groq" and settings.groq_api_key:
        try:
            raw = vision_llm.describe(images.load(image_refs[0]), _prompt(attributes, findings, lang))
            out = _parse(raw)
            out["source"] = "groq"
        except Exception:
            out = None                            # graceful fallback below
    if out is None:
        out = _template(attributes, findings, lang)
        out["source"] = "template"
    out["trigger"] = "finding" if findings else "high_risk"
    _cache[key] = out
    return out
