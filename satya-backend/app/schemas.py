"""Pydantic request models."""
from pydantic import BaseModel
from typing import Optional, Any


class LoginIn(BaseModel):
    username: str
    password: str


class ListingIn(BaseModel):
    sku_id: str
    lang: Optional[str] = None          # seller's chosen language; popped in the route, not an attribute
    category: str
    price: float
    title: Optional[str] = None
    description: Optional[str] = None
    # identity attributes (drive retrieval; stable under fixes)
    product_type: Optional[str] = None
    gender: str = "unisex"
    fabric: Optional[str] = None
    fit: Optional[str] = None
    pattern: Optional[str] = None
    sleeve: Optional[str] = None
    neck: Optional[str] = None
    occasion: Optional[str] = None
    brand: Optional[str] = None
    primary_color: Optional[str] = None
    # quality / disclosure signals (risk-model inputs; what the counterfactual flips).
    # fabric_stated + color_specificity are NOT accepted from the client — the server
    # derives them from the seller's copy (see ml/text_signals.py). size_chart_complete
    # is the one signal only the seller knows, so it stays an explicit input.
    size_chart_complete: bool = False
    photo_color_match: int = 1
    photo_fit_match: int = 1
    # product images (content-addressed refs from POST /listing/{sku}/image); identity
    image_refs: list[str] = []


class AcceptIn(BaseModel):
    sku_id: str
    feature: str
    lang: Optional[str] = None


class AnswerIn(BaseModel):
    sku_id: str
    attribute: str
    value: Any = True
    lang: Optional[str] = None


class ReturnIn(BaseModel):
    sku_id: str
    reason: str = "fit"
    returned: bool = True


class TicketIn(BaseModel):
    title: str
    body: str
    sku_id: Optional[str] = None
    source: str = "seller"


class TicketStatusIn(BaseModel):
    status: str


class ChatMsg(BaseModel):
    role: str
    content: str


class ChatIn(BaseModel):
    message: str
    history: list[ChatMsg] = []
    sku_id: Optional[str] = None
    lang: Optional[str] = None          # seller's chosen UI language (overrides the seed default)