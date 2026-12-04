# Research: Reservation & Booking Orchestration

## Decision: Library modules, not FastAPI routes, for AC-1..AC-6

- **Rationale**: Acceptance checks import `reservation.search`, `reservation.pricing`, `reservation.booking`, `reservation.orchestrator` directly. FastAPI is the declared stack but handlers are not in INTERFACE.md.
- **Alternatives considered**: HTTP API first — rejected; would not satisfy `checks/` without extra adapters.

## Decision: Shared `availability.py` for search, hold, and occupancy

- **Rationale**: Double-booking risk is two different overlap implementations. Occupied nights are `[check_in, check_out)`. Blockers are CONFIRMED and unexpired PENDING (`now < expires_at`).
- **Alternatives considered**: Duplicate overlap in search and booking — rejected.

## Decision: In-memory store only via `seed.get_store()`

- **Rationale**: Constitution. Each call is a fresh copy; tests do not leak. BookingService mutates the store instance it is given.
- **Alternatives considered**: SQL / files — out of scope.

## Decision: Injected `Clock` / `FakeClock`

- **Rationale**: AC-5 requires 14:59 vs 15:00 without wall time. `conftest.FakeClock` is the test clock.
- **Alternatives considered**: `datetime.now()` — forbidden.

## Decision: Pydantic v2 models for StayRequest, Quote, Booking

- **Rationale**: Stack requirement; keyword construction matches checks. Dataclasses would also work; Pydantic is already a dependency.
- **Alternatives considered**: Plain dataclasses — acceptable but unused stack.

## Decision: Round stay total once, half-up, 2 dp with Decimal ROUND_HALF_UP

- **Rationale**: `docs/PRICING.md` and spec FR-009. Built-in `round()` is banker's rounding and can miss 602.775 → 602.78.
- **Alternatives considered**: `round(x, 2)` — rejected for half-up.

## Decision: Nightly = base × season(night) × surge(night); stay = Σ nightly × (1−LOS) × (1−tier)

- **Rationale**: PRICING.md. Worked example 712.40; surge example 759.89 when nights 21–22 are 3/6.
- **Alternatives considered**: Apply surge to the stay subtotal once — rejected; nights can differ.

## Decision: Payment via provided MockPaymentGateway; keys `{booking_id}:{authorize|capture|refund}`

- **Rationale**: Gateway is already idempotent on key. MCP server wraps the same class; capture/refund are hook-gated. Tests must not log payment refs.
- **Alternatives considered**: New payment client — forbidden (no new deps, provided mock).

## Decision: Expire PENDING without refund; refund only CONFIRMED cancel

- **Rationale**: Hold only authorizes. Capture happens on confirm. Expiry must not call refund (would not be a second-refund bug on confirm path, but would be a false refund).
- **Alternatives considered**: Auto-refund authorize on expire — rejected; AC-6 refund is for CONFIRMED.

## Decision: Orchestrator picks cheapest quote among search hits

- **Rationale**: `demo.py` scene 4: six London rooms, cheapest R-LON-103 at 602.78 (twin 235, 3 nights, 5% LOS, Titanium 10%).
- **Alternatives considered**: First search hit — would not match the demo total.
