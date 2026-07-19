"""
Identity / retrieval embedding — vectorises PRODUCT IDENTITY for neighbour transfer.

IDENTITY (in the vector): structured attributes (category, product_type, gender, fabric,
fit, pattern, sleeve, neck, occasion, brand, primary_color, price band) + title + the
PRODUCT IMAGE. All answer "what product is this?" and are stable under listing fixes.

QUALITY / disclosure / dynamic stay OUT of the vector (they're risk-model inputs). A
counterfactual fix flips only quality features, so it can't move identity → the cohort is
stable and predicted drop == measured drop. Adding the image doesn't change this: the
image is identity too, and the stored identity vector is REUSED (never recomputed) on a
fix, so it stays byte-identical. (Swapping the photo or correcting an attribute is the
separate "re-embed" action, not a counterfactual fix.)

Backends (SATYA_EMBED_BACKEND), all emit settings.embed_dim, L2-normalised:
  * hashing (default): dependency-free text hash. Text-only identity; images are stored
    and used by later phases but do not enter the vector (hashing has no image encoder).
  * e5: multilingual-e5-small text embedding (text-only identity).
  * fashion_siglip: Marqo-FashionSigLIP — real image+text shared space; identity =
    fuse(text, image). Needs torch + open-clip + weights fetch.
  * local_multimodal: torch-free deterministic stand-in — fuses the hashing text vector
    with a content-hash image vector. Not semantically meaningful for images, but
    exercises the whole multimodal + fusion + faithfulness path offline (tests / demos
    where torch or model weights aren't available).

Image contributions are cached by content ref, so a photo is encoded at most once and the
fused vector is deterministic.
"""
from __future__ import annotations
import hashlib
import numpy as np
from ..config import settings, IDENTITY_ATTRS
from ..ml import features as F
from ..services import images

_st_model = None
_img_cache: dict[str, np.ndarray] = {}     # image ref -> unit image vector (per backend run)

_TEXT_ONLY = {"hashing", "e5"}
_MULTIMODAL = {"fashion_siglip", "local_multimodal"}


# --------------------------------------------------------------------------- text side
def identity_text(attributes: dict) -> str:
    """Canonical identity serialization — structured attributes as typed tokens plus the
    free-text title/description. Structured tokens make fabric/fit/pattern/occasion
    first-class signals rather than hoping the title mentions them."""
    band = F.encode_price_band(attributes.get("price"))
    parts = []
    for a in IDENTITY_ATTRS:
        if a == "price":
            parts.append(f"price_band:{band}")
            continue
        v = attributes.get(a)
        if v:
            parts.append(f"{a}:{str(v).strip().lower().replace(' ', '_')}")
    title = str(attributes.get("title", "") or "").strip().lower()
    desc = str(attributes.get("description", "") or "").strip().lower()
    return " ".join(parts + [title, desc]).strip()


def _hash_embed(text: str, dim: int) -> np.ndarray:
    """Word tokens + char 3/4/5-grams hashed into `dim`, signed, L2-normalised."""
    vec = np.zeros(dim, dtype=np.float32)
    tokens = text.split()
    grams = list(tokens)
    for tok in tokens:
        t = f"#{tok}#"
        for n in (3, 4, 5):
            grams.extend(t[i:i + n] for i in range(max(0, len(t) - n + 1)))
    for g in grams:
        h = int.from_bytes(hashlib.md5(g.encode("utf-8")).digest()[:8], "little")
        vec[h % dim] += 1.0 if (h >> 63) & 1 else -1.0
    return _unit(vec)


def _load_st():
    global _st_model
    if _st_model is None:
        from sentence_transformers import SentenceTransformer  # lazy: pulls torch
        _st_model = SentenceTransformer(settings.embed_model)
    return _st_model


def _text_vec(attributes: dict) -> np.ndarray:
    text = identity_text(attributes)
    if settings.embed_backend == "e5":
        v = np.asarray(_load_st().encode("passage: " + text, normalize_embeddings=True),
                       dtype=np.float32)
        _check_dim(v)
        return v
    if settings.embed_backend == "fashion_siglip":
        from . import multimodal
        v = multimodal.encode_text(text)
        _check_dim(v)
        return _unit(v)
    # hashing + local_multimodal share the hashing text side
    return _hash_embed(text, settings.embed_dim)


# -------------------------------------------------------------------------- image side
def _image_vec(ref: str) -> np.ndarray | None:
    if ref in _img_cache:
        return _img_cache[ref]
    if not images.exists(ref):
        return None
    data = images.load(ref)
    if settings.embed_backend == "fashion_siglip":
        from . import multimodal
        v = _unit(multimodal.encode_image(data))
    elif settings.embed_backend == "local_multimodal":
        # deterministic content-hash pseudo-embedding (offline stand-in, not semantic)
        v = _hash_embed("img:" + hashlib.sha256(data).hexdigest(), settings.embed_dim)
    else:
        return None
    _img_cache[ref] = v
    return v


# ------------------------------------------------------------------------------- fuse
def embed_text(text: str) -> np.ndarray:
    """Embed a raw string with the active text backend (for KB grounding / retrieval).
    Uses the same text encoder as identity, so it works offline under 'hashing'."""
    if settings.embed_backend == "e5":
        v = np.asarray(_load_st().encode("query: " + text, normalize_embeddings=True), dtype=np.float32)
        return v
    if settings.embed_backend == "fashion_siglip":
        from . import multimodal
        return _unit(multimodal.encode_text(text))
    return _hash_embed(text, settings.embed_dim)


def embed(attributes: dict, image_refs: list[str] | None = None) -> np.ndarray:
    """Fused, L2-normalised identity vector (float32, dim=settings.embed_dim).
    Excludes every quality/disclosure and dynamic field by construction."""
    text = _text_vec(attributes)
    if not image_refs or settings.embed_backend in _TEXT_ONLY:
        return text
    img_vecs = [v for v in (_image_vec(r) for r in image_refs) if v is not None]
    if not img_vecs:
        return text
    img = _unit(np.mean(img_vecs, axis=0))
    w_i = float(settings.image_weight)
    return _unit((1.0 - w_i) * text + w_i * img)


# ------------------------------------------------------------------------------ utils
def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return (v / n).astype(np.float32) if n > 0 else v.astype(np.float32)


def _check_dim(v: np.ndarray) -> None:
    if v.shape[0] != settings.embed_dim:
        raise RuntimeError(
            f"embed backend '{settings.embed_backend}' emits dim {v.shape[0]} != "
            f"SATYA_EMBED_DIM {settings.embed_dim}. Set SATYA_EMBED_DIM to match and re-init the DB."
        )
