"""
Turn a listing into the ordered risk-feature vector (config.FEATURES order, defined
once and nowhere else).

IDENTITY vs QUALITY decoupling (this is the important bit):
  * Identity VALUES (fabric='cotton', primary_color='navy blue', fit, pattern, ...)
    drive the embedding, NOT this risk vector.
  * The editable risk features here are QUALITY/DISCLOSURE signals, read from explicit
    keys and independent of the identity values:
      - fabric_stated:    is the fabric disclosed in the listing (not: what the fabric is)
      - size_chart_complete
      - color_specificity: how specifically the colour is NAMED in the listing (0/1/2),
                           independent of the true primary_color
      - photo_text_*_match: photo/text consistency
  * So the counterfactual can flip a disclosure/consistency feature without changing
    identity — the embedding does not move and neighbours stay fixed. Faithful.

Cold start: nothing here reads a listing's own return history. Neighbour stats come
from the pgvector cohort kNN; the category prior always exists — so a zero-sales
listing still yields a complete vector.

Dynamic marketplace features (seller_rating, recent_returns, seasonality, ...) are an
extension point: append them here and to config.FEATURES, then retrain. They must
stay OUT of the embedding (retrieval), which they already are.
"""
import numpy as np
from .. import config


def encode_color_specificity(color) -> int:
    """0 = missing, 1 = vague, 2 = specific. Used as a fallback when the listing does
    not carry an explicit color_specificity quality value."""
    if not color:
        return 0
    vague = {"multicolour", "multicolor", "assorted", "various", "printed", "mixed", "colourful"}
    return 1 if str(color).strip().lower() in vague else 2


def encode_price_band(price) -> int:
    """1 = <200, 2 = 200-500, 3 = 500+ (INR). price is identity (non-editable)."""
    if price is None:
        return 1
    price = float(price)
    if price < 200:
        return 1
    return 2 if price < 500 else 3


def encode_category(category) -> int:
    return config.CATEGORY_INDEX.get(str(category or "").strip().lower(), 0)


def _fabric_stated(attributes: dict) -> int:
    if "fabric_stated" in attributes:
        return int(bool(attributes.get("fabric_stated")))
    return int(bool(attributes.get("fabric")))          # fallback: disclosed iff fabric value present


def _color_specificity(attributes: dict) -> int:
    if "color_specificity" in attributes:
        return int(attributes.get("color_specificity") or 0)
    return encode_color_specificity(attributes.get("color"))  # fallback from listing colour text


def build_vector(attributes: dict,
                 self_consistency: dict | None = None,
                 neighbor_stats: dict | None = None,
                 prior: dict | None = None) -> np.ndarray:
    """Assemble one risk-feature vector in config.FEATURES order."""
    sc = self_consistency or {}
    nb = neighbor_stats or {}
    pr = prior or {}
    values = {
        "fabric_stated":          _fabric_stated(attributes),
        "size_chart_complete":    int(bool(attributes.get("size_chart_complete"))),
        "color_specificity":      _color_specificity(attributes),
        "price_band":             encode_price_band(attributes.get("price")),
        "category_encoded":       encode_category(attributes.get("category")),
        "photo_text_color_match": int(sc.get("color_match", 1)),
        "photo_text_fit_match":   int(sc.get("fit_match", 1)),
        "neighbor_return_rate":   float(nb.get("return_rate", config.BASE_RATE)),
        "category_risk_baseline": float(pr.get("baseline", config.BASE_RATE)),
        "category_outcome_count": int(pr.get("outcome_count", 0)),
    }
    return np.array([values[n] for n in config.FEATURE_NAMES], dtype=np.float64)


def vector_to_dict(vec: np.ndarray) -> dict:
    return {n: float(vec[i]) for i, n in enumerate(config.FEATURE_NAMES)}
