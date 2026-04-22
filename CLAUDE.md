# auction — simplest two-sided sealed-bid call auction

FastAPI over an in-memory `dict[UUID, Order]`. Single-round call auction,
first-price discriminatory on both sides (buyer pays their bid; seller
receives their ask; platform keeps the spread). Not strategy-proof — this
is a known trade-off, documented in README.

## Commands

- `uv sync` — install
- `uv run ruff check . && uv run ruff format --check . && uv run pyright && uv run pytest`
- `uv run uvicorn auction.api:app --reload`

## Non-negotiables

- `engine.clear` stays pure. No I/O, no mutation of input, no global state.
  The test `test_input_not_mutated` enforces this.
- Pyright strict mode across `src/` and `tests/`. Do not drop to basic mode.
- `OrderBook` methods stay at `add / cancel / list_open / remove_matched`.
  Add a helper here and you are growing scope.

## Explicit non-goals (from the build spec)

Persistence. Auth. Partial fills. Continuous matching. WebSockets.
Strategy-proof pricing. Fees. Frontend.

If one of these starts to feel necessary, stop and ask.

## Style

- Functional where natural; the matching engine is a pure function.
- `StrEnum` for `Side` (Python 3.11+ idiom — ruff's UP042 flags `str, Enum`).
- `zip(..., strict=False)` explicit so ruff's B905 is satisfied and the
  zip-to-shorter semantics are documented at the call site.
- `CreateOrderRequest` is a separate Pydantic model so clients cannot
  supply their own `id` or `created_at`.
