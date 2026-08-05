"""Support + assistant routes (seller-scoped)."""
from fastapi import APIRouter, Depends, HTTPException
from ..auth import require_seller
from ..schemas import TicketIn, TicketStatusIn, ChatIn
from ..services import support, chat

router = APIRouter(tags=["support"])


@router.post("/support/ticket")
def create_ticket(body: TicketIn, user=Depends(require_seller)):
    if not body.title.strip() or not body.body.strip():
        raise HTTPException(400, "title and body are required")
    return support.create_ticket(user["username"], body.title, body.body,
                                 sku_id=body.sku_id, source=body.source)


@router.get("/support/tickets")
def list_tickets(user=Depends(require_seller)):
    return {"tickets": support.list_tickets(user["username"])}


@router.get("/support/ticket/{ticket_id}")
def get_ticket(ticket_id: int, user=Depends(require_seller)):
    t = support.get_ticket(ticket_id, user["username"])
    if not t:
        raise HTTPException(404, "ticket not found")
    return t


@router.post("/support/ticket/{ticket_id}/status")
def set_status(ticket_id: int, body: TicketStatusIn, user=Depends(require_seller)):
    try:
        t = support.set_status(ticket_id, user["username"], body.status)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if not t:
        raise HTTPException(404, "ticket not found")
    return t


@router.post("/chat")
def chat_endpoint(body: ChatIn, user=Depends(require_seller)):
    return chat.answer(
        user["username"], body.message,
        history=[m.model_dump() for m in body.history],
        lang=(body.lang or user.get("lang", "en")), sku_id=body.sku_id,
    )