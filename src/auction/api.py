"""FastAPI app wrapping a single global OrderBook.

Endpoints:
    POST   /orders          create an order
    GET    /orders          list open orders, sorted as the engine sorts them
    DELETE /orders/{id}     cancel an order, 404 if not found
    POST   /clear           run one clearing round, remove matched, return result
"""

from uuid import UUID

from fastapi import FastAPI, HTTPException

from auction.engine import clear
from auction.models import (
    ClearingResult,
    CreateOrderRequest,
    Order,
    OrderListResponse,
    Side,
)
from auction.store import OrderBook

app = FastAPI(title="Auction", version="0.1.0")
book = OrderBook()


@app.post("/orders", response_model=Order)
def create_order(req: CreateOrderRequest) -> Order:
    order = Order(user_id=req.user_id, side=req.side, price=req.price)
    return book.add(order)


@app.get("/orders", response_model=OrderListResponse)
def list_orders() -> OrderListResponse:
    orders = book.list_open()
    bids = sorted(
        (o for o in orders if o.side == Side.BUY),
        key=lambda o: (-o.price, o.created_at),
    )
    asks = sorted(
        (o for o in orders if o.side == Side.SELL),
        key=lambda o: (o.price, o.created_at),
    )
    return OrderListResponse(bids=bids, asks=asks)


@app.delete("/orders/{order_id}", response_model=Order)
def cancel_order(order_id: UUID) -> Order:
    order = book.cancel(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="order not found")
    return order


@app.post("/clear", response_model=ClearingResult)
def run_clearing() -> ClearingResult:
    result = clear(book.list_open())
    book.remove_matched(result.matches)
    return result
