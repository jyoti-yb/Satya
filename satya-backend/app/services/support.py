"""Support service — create/list/view/update tickets, with light AI auto-triage on create."""
from ..db import tickets
from ..capabilities import triage


def create_ticket(seller_id: str, title: str, body: str, sku_id: str | None = None,
                  source: str = "seller") -> dict:
    t = triage.classify(title, body)                       # {category, severity}
    return tickets.create(seller_id, title.strip(), body.strip(),
                          t["category"], t["severity"], sku_id=sku_id, source=source)


def list_tickets(seller_id: str) -> list[dict]:
    return tickets.list_for_seller(seller_id)


def get_ticket(ticket_id: int, seller_id: str) -> dict | None:
    return tickets.get(ticket_id, seller_id)


def set_status(ticket_id: int, seller_id: str, status: str) -> dict | None:
    if status not in ("open", "in_progress", "resolved"):
        raise ValueError("invalid status")
    return tickets.set_status(ticket_id, seller_id, status)
