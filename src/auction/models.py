"""Pydantic models for the auction.

Four types:
    Side                 — buy or sell
    Order                — a single sealed bid or ask, one unit
    Match                — a paired buy-and-sell with prices and platform spread
    ClearingResult       — the output of a single call-auction clearing
    CreateOrderRequest   — request body for POST /orders (omits auto-generated fields)
"""

from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class Side(StrEnum):
    BUY = "buy"
    SELL = "sell"


class Order(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    user_id: str
    side: Side
    price: float = Field(gt=0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class CreateOrderRequest(BaseModel):
    """Request body for POST /orders.

    Separate from `Order` so clients cannot supply their own `id` or `created_at`;
    those are generated server-side.
    """

    user_id: str
    side: Side
    price: float = Field(gt=0)


class Match(BaseModel):
    buy_order_id: UUID
    sell_order_id: UUID
    buyer_pays: float
    seller_receives: float
    spread: float


class ClearingResult(BaseModel):
    matches: list[Match]
    total_spread: float
    unmatched_bids: int
    unmatched_asks: int


class OrderListResponse(BaseModel):
    """Response for GET /orders — bids descending by price, asks ascending,
    with earlier `created_at` breaking ties."""

    bids: list[Order]
    asks: list[Order]
