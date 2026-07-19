"""Support tickets store — durable state with a simple lifecycle (open/in_progress/resolved)."""
from .pool import conn


def create(seller_id: str, title: str, body: str, category: str, severity: str,
           sku_id: str | None = None, source: str = "seller") -> dict:
    with conn() as c:
        row = c.execute(
            "INSERT INTO support_tickets(seller_id, title, body, category, severity, sku_id, source) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING *",
            (seller_id, title, body, category, severity, sku_id, source),
        ).fetchone()
    return row


def list_for_seller(seller_id: str) -> list[dict]:
    with conn() as c:
        return c.execute(
            "SELECT * FROM support_tickets WHERE seller_id=%s ORDER BY created_at DESC",
            (seller_id,),
        ).fetchall()


def get(ticket_id: int, seller_id: str) -> dict | None:
    with conn() as c:
        return c.execute(
            "SELECT * FROM support_tickets WHERE id=%s AND seller_id=%s",
            (ticket_id, seller_id),
        ).fetchone()


def set_status(ticket_id: int, seller_id: str, status: str) -> dict | None:
    with conn() as c:
        return c.execute(
            "UPDATE support_tickets SET status=%s, updated_at=now() "
            "WHERE id=%s AND seller_id=%s RETURNING *",
            (status, ticket_id, seller_id),
        ).fetchone()
