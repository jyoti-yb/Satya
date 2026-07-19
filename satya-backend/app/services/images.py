"""
Content-addressed image storage.

Uploaded product images are written to settings.image_dir named by a content hash, so
the same bytes are stored once (dedup) and the ref IS the cache key for the image
embedding — re-analysing a listing after a quality fix never re-encodes the photo, which
keeps the identity vector byte-identical (faithfulness) for free.

A "ref" is `<sha256_16>.<ext>`. This is deliberately a filesystem store (a local volume
in docker); swapping to S3/GCS later touches only this module.
"""
from __future__ import annotations
import hashlib
from pathlib import Path
from ..config import settings

_MAGIC = {  # minimal sniff so refs get a sensible extension without a decode dependency
    b"\xff\xd8\xff": "jpg",
    b"\x89PNG\r\n\x1a\n": "png",
    b"RIFF": "webp",
    b"GIF8": "gif",
}


def _ext(data: bytes) -> str:
    for magic, ext in _MAGIC.items():
        if data.startswith(magic):
            return ext
    return "bin"


def _dir() -> Path:
    p = Path(settings.image_dir)
    p.mkdir(parents=True, exist_ok=True)
    return p


def save_bytes(data: bytes) -> str:
    """Store image bytes; return the content-addressed ref (idempotent by content)."""
    if not data:
        raise ValueError("empty image")
    digest = hashlib.sha256(data).hexdigest()[:16]
    ref = f"{digest}.{_ext(data)}"
    path = _dir() / ref
    if not path.exists():
        path.write_bytes(data)
    return ref


def load(ref: str) -> bytes:
    return (Path(settings.image_dir) / ref).read_bytes()


def exists(ref: str) -> bool:
    return (Path(settings.image_dir) / ref).exists()


def path(ref: str) -> str:
    return str(Path(settings.image_dir) / ref)
