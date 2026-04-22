"""Call-auction clearing engine.

Pure. No I/O. No mutation of inputs. One function.
"""

from auction.models import ClearingResult, Match, Order, Side


def clear(orders: list[Order]) -> ClearingResult:
    """Clear a single round of the call auction.

    Sort bids descending by price, asks ascending by price (ties broken by
    earlier `created_at`). Zip. For each pair, match iff `bid.price >= ask.price`;
    stop at the first pair that fails. Each matched buyer pays their own bid;
    each matched seller receives their own ask; platform keeps the spread.
    """
    bids = sorted(
        (o for o in orders if o.side == Side.BUY),
        key=lambda o: (-o.price, o.created_at),
    )
    asks = sorted(
        (o for o in orders if o.side == Side.SELL),
        key=lambda o: (o.price, o.created_at),
    )
    matches: list[Match] = []
    for buy, sell in zip(bids, asks, strict=False):
        if buy.price < sell.price:
            break
        matches.append(
            Match(
                buy_order_id=buy.id,
                sell_order_id=sell.id,
                buyer_pays=buy.price,
                seller_receives=sell.price,
                spread=buy.price - sell.price,
            )
        )
    return ClearingResult(
        matches=matches,
        total_spread=sum((m.spread for m in matches), 0.0),
        unmatched_bids=len(bids) - len(matches),
        unmatched_asks=len(asks) - len(matches),
    )
