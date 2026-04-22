"""Tests for the pure clearing engine."""

from datetime import UTC, datetime, timedelta

from auction.engine import clear
from auction.models import Order, Side


def _bid(price: float, created_at: datetime | None = None) -> Order:
    return Order(
        user_id="buyer",
        side=Side.BUY,
        price=price,
        created_at=created_at if created_at is not None else datetime.now(UTC),
    )


def _ask(price: float, created_at: datetime | None = None) -> Order:
    return Order(
        user_id="seller",
        side=Side.SELL,
        price=price,
        created_at=created_at if created_at is not None else datetime.now(UTC),
    )


def test_empty_book() -> None:
    result = clear([])
    assert result.matches == []
    assert result.total_spread == 0.0
    assert result.unmatched_bids == 0
    assert result.unmatched_asks == 0


def test_one_bid_no_ask() -> None:
    result = clear([_bid(10)])
    assert result.matches == []
    assert result.unmatched_bids == 1
    assert result.unmatched_asks == 0
    assert result.total_spread == 0.0


def test_one_ask_no_bid() -> None:
    result = clear([_ask(5)])
    assert result.matches == []
    assert result.unmatched_bids == 0
    assert result.unmatched_asks == 1


def test_bid_meets_ask_exact() -> None:
    result = clear([_bid(10), _ask(10)])
    assert len(result.matches) == 1
    m = result.matches[0]
    assert m.buyer_pays == 10.0
    assert m.seller_receives == 10.0
    assert m.spread == 0.0


def test_bid_above_ask() -> None:
    result = clear([_bid(10), _ask(5)])
    assert len(result.matches) == 1
    m = result.matches[0]
    assert m.buyer_pays == 10.0
    assert m.seller_receives == 5.0
    assert m.spread == 5.0
    assert result.total_spread == 5.0
    assert result.unmatched_bids == 0
    assert result.unmatched_asks == 0


def test_bid_below_ask() -> None:
    result = clear([_bid(5), _ask(10)])
    assert result.matches == []
    assert result.unmatched_bids == 1
    assert result.unmatched_asks == 1


def test_zip_match_with_break() -> None:
    """Bids [10, 8, 5], asks [4, 6, 9]: two matches, third pair fails."""
    bid10, bid8, bid5 = _bid(10), _bid(8), _bid(5)
    ask4, ask6, ask9 = _ask(4), _ask(6), _ask(9)
    result = clear([bid10, bid8, bid5, ask4, ask6, ask9])

    assert len(result.matches) == 2

    first, second = result.matches[0], result.matches[1]
    assert first.buy_order_id == bid10.id
    assert first.sell_order_id == ask4.id
    assert first.buyer_pays == 10.0
    assert first.seller_receives == 4.0
    assert first.spread == 6.0

    assert second.buy_order_id == bid8.id
    assert second.sell_order_id == ask6.id
    assert second.buyer_pays == 8.0
    assert second.seller_receives == 6.0
    assert second.spread == 2.0

    assert result.total_spread == 8.0
    assert result.unmatched_bids == 1
    assert result.unmatched_asks == 1


def test_equal_price_earlier_created_at_wins() -> None:
    early = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    late = early + timedelta(minutes=1)
    early_bid = _bid(10, created_at=early)
    late_bid = _bid(10, created_at=late)
    ask = _ask(5)

    # Submit in reverse order to ensure the sort (not the input order) decides.
    result = clear([late_bid, early_bid, ask])

    assert len(result.matches) == 1
    assert result.matches[0].buy_order_id == early_bid.id


def test_equal_ask_earlier_created_at_wins() -> None:
    early = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    late = early + timedelta(minutes=1)
    early_ask = _ask(5, created_at=early)
    late_ask = _ask(5, created_at=late)
    bid = _bid(10)

    result = clear([bid, late_ask, early_ask])

    assert len(result.matches) == 1
    assert result.matches[0].sell_order_id == early_ask.id


def test_total_spread_sums_matches() -> None:
    bids = [_bid(p) for p in (10, 8, 7)]
    asks = [_ask(p) for p in (1, 2, 3)]
    result = clear([*bids, *asks])
    assert len(result.matches) == 3
    assert result.total_spread == sum(m.spread for m in result.matches)
    assert result.total_spread == (10 - 1) + (8 - 2) + (7 - 3)


def test_input_not_mutated() -> None:
    """The engine is pure; caller's list should be untouched."""
    bids = [_bid(10), _bid(5)]
    asks = [_ask(4), _ask(6)]
    inputs = [*bids, *asks]
    snapshot = list(inputs)
    _ = clear(inputs)
    assert inputs == snapshot
