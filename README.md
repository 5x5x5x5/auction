# auction

Simplest possible two-sided sealed-bid call auction. FastAPI over an in-memory order book.

## Mechanism

Single-round call auction, first-price discriminatory on both sides:

1. Sort bids descending by price, asks ascending by price (earlier `created_at` wins ties).
2. Zip the two sorted lists. For the *i*-th pair, match iff `bid.price >= ask.price`; stop at the first pair that fails.
3. Matched buyer pays their own bid. Matched seller receives their own ask. Platform keeps the spread on every matched pair.

Not strategy-proof — deliberate trade-off for simplicity. The alternative (McAfee 1992 or a VCG scheme) is deferred.

## Commands

```bash
uv sync                               # install deps
uv run ruff check .                   # lint
uv run ruff format --check .          # format check
uv run pyright                        # type-check, strict
uv run pytest                         # run tests
uv run uvicorn auction.api:app --reload   # serve locally
```

## API

| Method  | Path              | Body / params                          | Response         |
| ------- | ----------------- | -------------------------------------- | ---------------- |
| POST    | `/orders`         | `{user_id, side: "buy"/"sell", price}` | `Order`          |
| GET     | `/orders`         | —                                      | `{bids, asks}`   |
| DELETE  | `/orders/{id}`    | —                                      | `Order` / 404    |
| POST    | `/clear`          | —                                      | `ClearingResult` |

`/clear` mutates the book: matched orders are removed.

## Example

```bash
curl -X POST localhost:8000/orders -H 'Content-Type: application/json' \
     -d '{"user_id":"alice","side":"buy","price":10.0}'
curl -X POST localhost:8000/orders -H 'Content-Type: application/json' \
     -d '{"user_id":"carol","side":"sell","price":4.0}'
curl -X POST localhost:8000/clear
# → one match, 10.0 paid, 4.0 received, 6.0 spread
```

## Scope

One unit per order. No quantities, no partial fills, no persistence, no auth, no fees, no continuous matching. See `Explicitly out of scope` in the build spec for the full list.
