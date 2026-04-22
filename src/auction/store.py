"""In-memory order book.

Thin wrapper around `dict[UUID, Order]`. Out-of-scope: persistence.
"""

from uuid import UUID

from auction.models import Match, Order


class OrderBook:
    def __init__(self) -> None:
        self._orders: dict[UUID, Order] = {}

    def add(self, order: Order) -> Order:
        self._orders[order.id] = order
        return order

    def cancel(self, order_id: UUID) -> Order | None:
        return self._orders.pop(order_id, None)

    def list_open(self) -> list[Order]:
        return list(self._orders.values())

    def remove_matched(self, matches: list[Match]) -> None:
        for m in matches:
            self._orders.pop(m.buy_order_id, None)
            self._orders.pop(m.sell_order_id, None)
