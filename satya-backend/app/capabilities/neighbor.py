"""Neighbour transfer (cold start) — thin wrapper over the tiered pgvector cohort kNN."""
from ..db import vectors


def neighbor_stats(embedding, category: str, gender: str, price=None, attrs=None,
                   exclude_sku: str | None = None) -> dict:
    return vectors.neighbour_stats(embedding, category, gender, price=price, attrs=attrs,
                                   exclude_sku=exclude_sku)
