"""
Ask when unsure. The ASK trigger is an INFORMATION GAP — a missing disclosure the
seller can supply — decoupled from the conformal number. Questions are framed as
DISCLOSURE prompts ("state the fabric in your listing"), so answering flips a
quality/disclosure feature (not an identity value); the embedding does not move and
the cohort stays stable. One targeted question, in the seller's language.

(Clarifications that reveal a genuinely-unknown IDENTITY value and therefore should
re-embed and re-cohort are a documented extension; here we keep the single faithful
disclosure path.)
"""
from ..ml.features import _fabric_stated, _color_specificity

RISK_FLOOR = 0.15

# attribute -> quality key the answer sets (all quality/disclosure, never identity)
ANSWER_KEY = {"size_chart_complete": "size_chart_complete",
              "fabric_stated": "fabric_stated",
              "color_specificity": "color_specificity"}

_QUESTIONS = {
    "size_chart_complete": {
        "en": "Add exact measurements — a complete size chart cuts fit returns most.",
        "hi": "Poora size chart (measurement) add karein — isse fit-return sabse zyada kam hote hain.",
        "ta": "\u0b9a\u0bb0\u0bbf\u0baf\u0bbe\u0ba9 \u0b85\u0bb3\u0bb5\u0bc1\u0b95\u0bb3\u0bc8\u0b9a\u0bcd \u0b9a\u0bc7\u0bb0\u0bcd\u0b95\u0bcd\u0b95\u0bb5\u0bc1\u0bae\u0bcd \u2014 \u0bae\u0bc1\u0bb4\u0bc1 size chart fit return-\u0b90 \u0b95\u0bc1\u0bb1\u0bc8\u0b95\u0bcd\u0b95\u0bc1\u0bae\u0bcd.",
        "te": "\u0c16\u0c1a\u0c4d\u0c1a\u0c3f\u0c24\u0c2e\u0c48\u0c28 \u0c15\u0c4a\u0c32\u0c24\u0c32\u0c41 \u0c1a\u0c47\u0c30\u0c4d\u0c1a\u0c02\u0c21\u0c3f \u2014 \u0c2a\u0c42\u0c30\u0c4d\u0c24\u0c3f size chart fit return\u0c32\u0c28\u0c41 \u0c1a\u0c3e\u0c32\u0c3e \u0c24\u0c17\u0c4d\u0c17\u0c3f\u0c38\u0c4d\u0c24\u0c41\u0c02\u0c26\u0c3f.",
    },
    "fabric_stated": {
        "en": "State the fabric in your listing — buyers return when the material isn't mentioned.",
        "hi": "Listing mein fabric likhein — material na likhe hone par log return karte hain.",
        "ta": "\u0b89\u0b99\u0bcd\u0b95\u0bb3\u0bcd \u0baa\u0b9f\u0bcd\u0b9f\u0bbf\u0baf\u0bb2\u0bbf\u0bb2\u0bcd \u0ba4\u0bc1\u0ba3\u0bbf\u0baf\u0bc8\u0b95\u0bcd \u0b95\u0bc1\u0bb1\u0bbf\u0baa\u0bcd\u0baa\u0bbf\u0b9f\u0bc1\u0b99\u0bcd\u0b95\u0bb3\u0bcd \u2014 \u0bae\u0bc6\u0b9f\u0bcd\u0b9f\u0bc0\u0bb0\u0bbf\u0baf\u0bb2\u0bcd \u0b87\u0bb2\u0bcd\u0bb2\u0bc8\u0baf\u0bc6\u0ba9\u0bbf\u0bb2\u0bcd return \u0b86\u0b95\u0bc1\u0bae\u0bcd.",
        "te": "\u0c2e\u0c40 \u0c32\u0c3f\u0c38\u0c4d\u0c1f\u0c3f\u0c02\u0c17\u0c4d\u200c\u0c32\u0c4b \u0c2b\u0c3e\u0c2c\u0c4d\u0c30\u0c3f\u0c15\u0c4d \u0c30\u0c3e\u0c2f\u0c02\u0c21\u0c3f \u2014 \u0c2e\u0c46\u0c1f\u0c40\u0c30\u0c3f\u0c2f\u0c32\u0c4d \u0c32\u0c47\u0c15\u0c2a\u0c4b\u0c24\u0c47 return \u0c05\u0c35\u0c41\u0c24\u0c3e\u0c2f\u0c3f.",
    },
    "color_specificity": {
        "en": "Name the colour specifically (e.g. 'navy blue') — a vague colour drives 'not as described' returns.",
        "hi": "Colour ka specific naam likhein (jaise 'navy blue') — dhundhla naam 'not as described' return badhata hai.",
        "ta": "\u0ba8\u0bbf\u0bb1\u0ba4\u0bcd\u0ba4\u0bc8\u0b95\u0bcd \u0b95\u0bc1\u0bb1\u0bbf\u0baa\u0bcd\u0baa\u0bbf\u0b9f\u0bcd\u0b9f\u0bc1\u0b9a\u0bcd \u0b9a\u0bca\u0bb2\u0bcd\u0bb2\u0bc1\u0b99\u0bcd\u0b95\u0bb3\u0bcd (\u0b8e.\u0b95\u0bbe. 'navy blue') \u2014 \u0ba4\u0bc6\u0bb3\u0bbf\u0bb5\u0bbf\u0ba9\u0bcd\u0bae\u0bc8 return-\u0b90 \u0b95\u0bc1\u0bb1\u0bc8\u0b95\u0bcd\u0b95\u0bc1\u0bae\u0bcd.",
        "te": "\u0c30\u0c02\u0c17\u0c41\u0c28\u0c41 \u0c16\u0c1a\u0c4d\u0c1a\u0c3f\u0c24\u0c02\u0c17\u0c3e \u0c30\u0c3e\u0c2f\u0c02\u0c21\u0c3f (\u0c09\u0c26\u0c3e: 'navy blue') \u2014 \u0c05\u0c38\u0c4d\u0c2a\u0c37\u0c4d\u0c1f \u0c30\u0c02\u0c17\u0c41 return\u0c32\u0c28\u0c41 \u0c2a\u0c46\u0c02\u0c1a\u0c41\u0c24\u0c41\u0c02\u0c26\u0c3f.",
    },
}


def from_findings(findings: list[dict] | None, lang: str = "en") -> dict | None:
    """A verified contradiction (image vs stated text — colour/fabric/price) is a more
    specific, more actionable ask than a disclosure gap, so it takes precedence. When
    several exist, ask the highest-priority one (MISMATCH_PRIORITY). Answering corrects
    the STATED attribute (identity) -> re-embed + re-verify."""
    from ..config import MISMATCH_QUESTION, MISMATCH_PRIORITY
    by_attr = {}
    for f in (findings or []):
        by_attr.setdefault(f.get("attribute"), f)
    for attr in MISMATCH_PRIORITY:
        f = by_attr.get(attr)
        if not f or attr not in MISMATCH_QUESTION:
            continue
        tmpl = MISMATCH_QUESTION[attr]
        q = tmpl.get(lang, tmpl["en"]).format(observed=f["observed"], stated=f["stated"])
        return {"attribute": attr, "question": q, "observed": f["observed"],
                "stated": f["stated"], "kind": "mismatch", "source": f.get("source", "vision")}
    return None


def maybe_ask(attributes: dict, risk: float, lang: str = "en") -> dict | None:
    if risk < RISK_FLOOR:
        return None
    if not attributes.get("size_chart_complete"):
        key = "size_chart_complete"
    elif not _fabric_stated(attributes):
        key = "fabric_stated"
    elif _color_specificity(attributes) < 2:
        key = "color_specificity"
    else:
        return None
    q = _QUESTIONS[key].get(lang, _QUESTIONS[key]["en"])
    return {"attribute": key, "question": q}
