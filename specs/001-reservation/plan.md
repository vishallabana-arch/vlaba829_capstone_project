# Implementation Plan: Reservation & Booking Orchestration

**Branch**: `001-reservation` | **Date**: 2026-12-04 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-reservation/spec.md`

## Summary

Guests search rooms and flights, receive a stay quote (season → occupancy surge → LOS → tier), then book through hold (15 min, authorize) → human confirm (capture) → cancel with a single refund. Implementation is a library in `src/reservation/` behind [docs/INTERFACE.md](../../docs/INTERFACE.md). In-memory store via `seed.get_store()`. Injected clock. Provided `MockPaymentGateway`. No new dependencies. FastAPI stays unused for AC-1..AC-6 (thin handlers later if needed).

## Technical Context

**Language/Version**: Python 3.11+

**Primary Dependencies**: FastAPI, Pydantic v2, pytest (already in requirements.txt). No new runtime packages.

**Storage**: In-memory `seed.get_store(1)` copy of the synthetic dataset

**Testing**: pytest (`tests/` first, then `checks/` gate)

**Target Platform**: Local library + pytest; optional stdio MCP payment mock

**Project Type**: Domain library with an orchestrator (not a UI)

**Performance Goals**: Correctness on the published seed (18 rooms, 10 flights, 6 guests)

**Constraints**: Injected clock; no `datetime.now()` in business logic; no PII; signatures fixed; never edit `checks/`

**Scale/Scope**: AC-1..AC-6 + governance + `demo.py` scene 4 (London 10–13 Jan, G-005, R-LON-103 @ 602.78)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- Business logic in `src/reservation/*`. Pass.
- Inject clock; never `datetime.now()` in business logic. Pass.
- No code without approved spec (`spec.md` Status: Clarified). Pass.
- Failing test per AC before implementation. Pass (TDD order below).
- Public signatures follow INTERFACE.md. Never edit `checks/`. Pass.
- Data only through `seed.get_store()`. No `data/pii/`. Pass.
- Identifiers only (`booking_id`, `guest_id`) in logs/tests/commits. Pass.
- States: PENDING → CONFIRMED → CANCELLED, or PENDING → CANCELLED. Pass.
- Holds expire at `pricing_rules.hold_minutes` (15); expired never block. Pass.
- `confirm` / refund-on-cancel require named `approved_by`. Pass.
- Payment idempotency key = `booking_id` + operation. Pass.
- Every transition writes audit `{booking_id, from, to, at, actor}`. Pass.

Post-design: unchanged. No constitution violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-reservation/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── interface.md
└── spec.md
```

### Source Code (repository root)

```text
src/reservation/
├── __init__.py          # existing
├── clock.py             # PROVIDED
├── payment.py           # PROVIDED MockPaymentGateway
├── errors.py            # NotAvailable, ApprovalRequired, InvalidTransition, NotFound
├── models.py            # StayRequest, Quote, BreakdownStep, Booking
├── availability.py      # shared nights / overlap / blocking (search + hold + surge)
├── search.py            # search_rooms, search_flights
├── pricing.py           # price_stay (pricing-agent)
├── booking.py           # BookingService (booking-agent)
└── orchestrator.py      # Orchestrator.book_stay

tests/
├── test_seed.py         # existing
├── test_search.py       # AC-1
├── test_pricing.py      # AC-2
├── test_booking.py      # AC-3..AC-6 + governance
└── test_orchestrator.py # book_stay e2e

checks/test_acceptance.py  # DO NOT EDIT
```

**Structure Decision**: Single library under `src/reservation/`. Shared `availability.py` so search, hold, and occupancy surge cannot diverge (double-booking risk).

## Complexity Tracking

> No constitution violations.

## Topology

Orchestrator + pricing-agent, booking-agent, payment-agent. Search and shared types are owned by the main agent.

- **AC-1** → `search.py` / `tests/test_search.py`
- **AC-2** → `pricing.py` / `tests/test_pricing.py` (pricing-agent)
- **AC-3..AC-6** → `booking.py` / `tests/test_booking.py` (booking-agent)
- **Payment keys** → `booking.py` calling `MockPaymentGateway` with `f"{booking_id}:{op}"` (payment-agent)
- **Governance / e2e** → `orchestrator.py` / `tests/test_orchestrator.py`

TDD order: errors/models/availability → search → pricing → booking (hold, double-book, expire, refund-once) → orchestrator.

## Risks

- **Double-booking**: one availability helper; check-then-insert in `hold()`; treat `now >= expires_at` as non-blocking.
- **Refund twice**: stable key `{booking_id}:refund`; skip gateway if already CANCELLED with `refund_id`; never refund on expire of PENDING.
