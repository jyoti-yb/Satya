"""
Marqo-FashionSigLIP — a real multimodal embedding model (open, free) that embeds product
IMAGES and TEXT into one shared 768-d space. Fine-tuned from ViT-B-16-SigLIP on 1M+
fashion products, so visually-similar garments land near each other regardless of how the
title is worded — exactly the identity signal Satya wants for cohort retrieval.

The same shared space is what Phase 2 will use for zero-shot attribute verification
(embed the image, embed candidate attribute phrases, softmax) to ground the currently
mocked photo↔text consistency features. Here in Phase 1 we only use it for identity.

Lazy-imports torch/open-clip and fetches weights on first use, so the app runs without
torch when this backend isn't selected. Image embeddings are cached by content ref by the
caller (adapters/embeddings.py), so a photo is encoded at most once.
"""
from __future__ import annotations
import io
import numpy as np

_model = None
_preprocess = None
_tokenizer = None


def _load():
    global _model, _preprocess, _tokenizer
    if _model is None:
        import open_clip  # lazy: pulls torch
        from ..config import settings
        _model, _, _preprocess = open_clip.create_model_and_transforms(settings.fashion_siglip_model)
        _tokenizer = open_clip.get_tokenizer(settings.fashion_siglip_model)
        _model.eval()
    return _model


def encode_text(text: str) -> np.ndarray:
    import torch
    model = _load()
    with torch.no_grad():
        toks = _tokenizer([text])
        feats = model.encode_text(toks, normalize=True)
    return feats[0].cpu().numpy().astype(np.float32)


def encode_image(image_bytes: bytes) -> np.ndarray:
    import torch
    from PIL import Image
    model = _load()
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    with torch.no_grad():
        tensor = _preprocess(img).unsqueeze(0)
        feats = model.encode_image(tensor, normalize=True)
    return feats[0].cpu().numpy().astype(np.float32)
