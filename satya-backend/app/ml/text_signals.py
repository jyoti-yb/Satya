"""
Text-derived DISCLOSURE quality signals (backend-authoritative).

The seller never self-reports these. We read the buyer-facing copy (title +
description) the seller actually wrote and derive:

  * fabric_stated:     is a fabric NAMED in the copy buyers see? This is disclosure
                       of the fabric, deliberately distinct from the structured
                       `fabric` identity value — a seller can pick 'cotton' in the
                       dropdown (identity) yet never mention it in the listing, which
                       is a real, fixable gap.
  * color_specificity: how specifically the colour is named IN THE COPY
                       (2 = a specific shade like 'navy blue', 1 = a bare/vague colour
                       word like 'blue' or 'multicolour', 0 = no colour word at all).

`size_chart_complete` stays an explicit seller signal — it cannot be inferred from
copy, and only the seller knows whether real measurements are present.

Why this matters: it keeps IDENTITY (what the product is) cleanly separate from
DISCLOSURE QUALITY (how well the listing communicates it). Two listings with an
identical fabric/colour identity can differ in disclosure quality, so the
counterfactual's levers become real and its advice actionable ("name the fabric in
your title") — instead of the old wiring, where picking a dropdown value silently
forced the quality signal to its healthy value and left the size chart as the only
lever the fix planner could ever pull.
"""
from __future__ import annotations
import re
from .. import config

_WORD = re.compile(r"[a-z0-9]+")


def _blob(attributes: dict) -> str:
    """The buyer-facing copy we derive from: title + description, lowercased."""
    parts = [str(attributes.get("title") or ""), str(attributes.get("description") or "")]
    return " ".join(parts).lower().strip()


def _ascii_tokens(text: str) -> set[str]:
    return set(_WORD.findall(text))


def fabric_stated_from_text(attributes: dict) -> int:
    """1 iff a fabric term appears in the copy. Recognises the canonical English names
    (config.FABRICS) and every multilingual variant in config.FABRIC_SYNONYMS, so a
    Hindi/Tamil/Telugu fabric word in the listing still counts as disclosed."""
    text = _blob(attributes)
    if not text:
        return 0
    tokens = _ascii_tokens(text)
    for canon, variants in config.FABRIC_SYNONYMS.items():
        for term in (canon, *variants):
            t = str(term).lower()
            if t.isascii():
                if t in tokens:            # word-level match for latin scripts
                    return 1
            elif t in text:                # substring for non-latin scripts (hi/ta/te)
                return 1
    for fab in config.FABRICS:             # canonical names not covered by synonyms
        if str(fab).lower() in tokens:
            return 1
    return 0


def color_specificity_from_text(attributes: dict) -> int:
    """2 = a specific shade is named, 1 = only a bare/vague colour word, 0 = none."""
    text = _blob(attributes)
    if not text:
        return 0
    tokens = _ascii_tokens(text)

    # specific named shades (single- or multi-word, e.g. 'maroon', 'navy blue')
    for term in config.SPECIFIC_COLOR_TERMS:
        if " " in term:
            if term in text:               # multi-word -> substring
                return 2
        elif term in tokens:               # single word -> token match
            return 2
    # '<modifier> <basic>' bigrams also read as specific (e.g. 'dark green', 'light pink')
    words = text.split()
    for a, b in zip(words, words[1:]):
        if a in config.COLOR_MODIFIERS and b in config.BASIC_COLOR_TERMS:
            return 2
    # a bare basic colour or a vague descriptor -> weakly specific
    if (tokens & config.BASIC_COLOR_TERMS) or (tokens & config.VAGUE_COLOR_TERMS):
        return 1
    return 0


def apply_disclosure_signals(attributes: dict) -> dict:
    """Return a copy of `attributes` with fabric_stated / color_specificity derived
    from the copy.

    Fill-if-absent by design: the production HTTP path never sends these fields (they
    were removed from ListingIn), so real sellers always get the derived, backend-
    authoritative value. Internal test harnesses that pin a scenario by passing the
    keys explicitly keep control. `size_chart_complete` is never touched here.
    """
    out = dict(attributes)
    if "fabric_stated" not in out:
        out["fabric_stated"] = fabric_stated_from_text(out)
    if "color_specificity" not in out:
        out["color_specificity"] = color_specificity_from_text(out)
    return out
