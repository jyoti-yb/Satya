"""Listing repository: upsert (attributes + identity vector) and reads."""
import numpy as np
from psycopg.types.json import Jsonb
from .pool import conn
from ..ml import features as F


def upsert(sku_id: str, seller_id: str, state: str, attributes: dict, embedding) -> None:
    """Insert or update a listing with its denormalized identity columns + vector.
    category, gender, product_type and price_band are identity (never touched by a
    fix), so they are safe to denormalize for the filtered cohort retrieval."""
    category = str(attributes.get("category", "")).lower()
    gender = str(attributes.get("gender", "unisex")).lower()
    product_type = attributes.get("product_type")
    price_band = F.encode_price_band(attributes.get("price"))
    image_refs = attributes.get("image_refs") or []
    vec = np.asarray(embedding, dtype=np.float32)
    with conn() as c:
        c.execute(
            "INSERT INTO listings(sku_id, seller_id, state, category, gender, product_type, "
            "price_band, attributes, image_refs, embedding) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
            "ON CONFLICT (sku_id) DO UPDATE SET "
            "  state=EXCLUDED.state, category=EXCLUDED.category, gender=EXCLUDED.gender, "
            "  product_type=EXCLUDED.product_type, price_band=EXCLUDED.price_band, "
            "  attributes=EXCLUDED.attributes, image_refs=EXCLUDED.image_refs, "
            "  embedding=EXCLUDED.embedding, updated_at=now()",
            (sku_id, seller_id, state, category, gender, product_type, price_band,
             Jsonb(attributes), Jsonb(image_refs), vec),
        )


def update_attributes(sku_id: str, attributes: dict) -> None:
    """Update only the attributes (used after a fix / clarification). Identity columns
    and the embedding are intentionally left unchanged — that is the faithfulness
    contract: a quality edit must not move the listing in vector space."""
    with conn() as c:
        c.execute(
            "UPDATE listings SET attributes=%s, updated_at=now() WHERE sku_id=%s",
            (Jsonb(attributes), sku_id),
        )


def get(sku_id: str) -> dict | None:
    with conn() as c:
        return c.execute("SELECT * FROM listings WHERE sku_id=%s", (sku_id,)).fetchone()


def get_attributes(sku_id: str) -> dict | None:
    row = get(sku_id)
    return row["attributes"] if row else None


def set_outcome(sku_id: str, outcome: float) -> None:
    with conn() as c:
        c.execute("UPDATE listings SET outcome=%s, updated_at=now() WHERE sku_id=%s", (outcome, sku_id))


def by_seller(seller_id: str) -> list[dict]:
    with conn() as c:
        return c.execute(
            "SELECT l.sku_id, l.category, l.state, l.attributes, "
            "       s.score, s.confidence_tier, s.action, s.stale_flag, "
            "       (SELECT count(*) FROM return_events r WHERE r.sku_id=l.sku_id) AS return_count "
            "FROM listings l LEFT JOIN sku_risk_scores s ON s.sku_id=l.sku_id "
            "WHERE l.seller_id=%s ORDER BY s.score DESC NULLS LAST",
            (seller_id,),
        ).fetchall()


def all_scored() -> list[dict]:
    with conn() as c:
        return c.execute(
            "SELECT l.sku_id, l.seller_id, l.state, l.category, "
            "       s.score, s.confidence_tier, s.action, s.stale_flag "
            "FROM listings l LEFT JOIN sku_risk_scores s ON s.sku_id=l.sku_id "
            "ORDER BY s.score DESC NULLS LAST"
        ).fetchall()
