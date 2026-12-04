# Tasks: Reservation & Booking Orchestration

**Input**: Design documents from `/specs/001-reservation/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Included. Constitution requires a failing test for each of AC-1..AC-6 before implementation.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: User story label (US1..US5)
- Exact file paths in every description

## Path Conventions

- Single project: `src/reservation/`, `tests/` at repository root

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the existing starter; add no new runtime packages

- [ ] T001 Confirm stack in requirements.txt (Python 3.11+, FastAPI, Pydantic v2, pytest). No new packages.
- [ ] T002 [P] Keep src/reservation/clock.py and src/reservation/payment.py as provided. Do not edit checks/.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared errors, models, and availability rules that every story uses

**CRITICAL**: No user story work until this phase is complete

- [ ] T003 [P] Add NotAvailable, ApprovalRequired, InvalidTransition, NotFound in src/reservation/errors.py
- [ ] T004 [P] Add StayRequest, Quote, BreakdownStep, Booking in src/reservation/models.py citing data-model.md StayRequest.*, Quote.total, Quote.breakdown, Booking.status
- [ ] T005 Shared nights/overlap/blocking in src/reservation/availability.py: occupied nights [check_in, check_out), blockers CONFIRMED + unexpired PENDING (now < expires_at) citing data-model.md Booking.check_in, Booking.check_out, Booking.status, Booking.expires_at

**Checkpoint**: Foundation ready — user stories can start

---

## Phase 3: User Story 1 - Search rooms and flights (Priority: P1) — MVP

**Goal**: Return only rooms free for the full stay and flights with enough seats (AC-1)

**Independent Test**: Miami 21–24 Dec 2026, 2 guests returns exactly R-MIA-102..106, not R-MIA-101; 4-guest search from 23 Dec excludes R-MIA-101; same-day stay raises ValueError; MIA→JFK 20 Dec returns FL-1001; LHR→MIA 27 Dec is empty

### Tests for User Story 1

> Write these tests FIRST; they MUST fail before implementation

- [ ] T006 [P] [US1] Failing AC-1 tests in tests/test_search.py

### Implementation for User Story 1

- [ ] T007 [US1] Implement search_rooms and search_flights in src/reservation/search.py using src/reservation/availability.py. Cite data-model.md Room.max_occupancy, Flight.seats_available

**Checkpoint**: `python -m pytest tests/test_search.py -q` green; AC-1 checks can pass once later stories exist

---

## Phase 4: User Story 2 - Quote a stay with ordered dynamic pricing (Priority: P2)

**Goal**: Stay total with steps season → occupancy_surge → los_discount → tier_discount (AC-2). Owner: pricing-agent.

**Independent Test**: R-MIA-104 Platinum 21–24 Dec 2026 totals 712.40 with four steps in order; after two extra Miami holds totals 759.89; R-NYC-101 Member 10–12 Feb 2027 totals 558.00

### Tests for User Story 2

- [ ] T008 [P] [US2] Failing AC-2 tests in tests/test_pricing.py

### Implementation for User Story 2

- [ ] T009 [US2] Implement price_stay in src/reservation/pricing.py: season, occupancy surge, LOS, tier; occupancy from data-model.md Occupancy; round stay total once half-up 2 dp (Quote.total)

**Checkpoint**: `python -m pytest tests/test_pricing.py -q` green (surge case needs hold from US3)

---

## Phase 5: User Story 3 - Hold, pay, then confirm (Priority: P1)

**Goal**: 15-minute PENDING hold, authorize, no double-booking, named confirm captures payment (AC-3, AC-4). Owners: booking-agent, payment-agent.

**Independent Test**: Hold is PENDING with expires_at = now + 15 min; overlapping hold raises NotAvailable; adjacent stay on check-out day succeeds; confirm without approved_by raises ApprovalRequired; payment.calls has authorize then capture. Keys `{booking_id}:authorize` and `{booking_id}:capture`

### Tests for User Story 3

- [ ] T010 [P] [US3] Failing AC-3, AC-4, and approval tests in tests/test_booking.py

### Implementation for User Story 3

- [ ] T011 [US3] Implement BookingService.hold, confirm, and audit in src/reservation/booking.py. Cite data-model.md Booking.status, Booking.expires_at, Booking.auth_ref, Booking.payment_ref, Audit entry.actor
- [ ] T012 [US3] Wire MockPaymentGateway in src/reservation/booking.py with stable idempotency keys f"{booking_id}:authorize" and f"{booking_id}:capture" only (double-refund risk if keys vary)

**Checkpoint**: Hold, overlap reject, and confirm-with-approver work on tests/test_booking.py

---

## Phase 6: User Story 4 - Expire unpaid holds (Priority: P2)

**Goal**: Scheduler cancels PENDING holds at now >= expires_at and releases inventory (AC-5)

**Independent Test**: At 14:59 expire_holds does not cancel; at 15:00+ status CANCELLED and room appears in search; confirm of expired hold raises InvalidTransition; payment.calls has authorize only (no refund)

### Tests for User Story 4

- [ ] T013 [P] [US4] Failing AC-5 expiry tests in tests/test_booking.py

### Implementation for User Story 4

- [ ] T014 [US4] Implement expire_holds() in src/reservation/booking.py. Audit actor scheduler. Do not call refund

**Checkpoint**: AC-5 tests green; expired holds never block search

---

## Phase 7: User Story 5 - Cancel with refund (Priority: P2)

**Goal**: Cancel CONFIRMED once with named approver; repeat cancel is idempotent (AC-6)

**Independent Test**: Cancel twice → one refund in payment.calls, same refund_id; empty approved_by refused; a new hold on that room succeeds

### Tests for User Story 5

- [ ] T015 [P] [US5] Failing AC-6 cancel/refund-once tests in tests/test_booking.py

### Implementation for User Story 5

- [ ] T016 [US5] Implement cancel() in src/reservation/booking.py with key f"{booking_id}:refund"; skip gateway if already CANCELLED with refund_id. Cite data-model.md Booking.refund_id

**Checkpoint**: AC-6 and governance approval/audit tests green

---

## Phase 8: Orchestrator & Polish

**Purpose**: End-to-end book_stay and quickstart validation

- [ ] T017 [P] Failing e2e tests in tests/test_orchestrator.py
- [ ] T018 Implement Orchestrator.book_stay in src/reservation/orchestrator.py with status in no_availability, awaiting_approval, confirmed; cheapest quote; demo trace
- [ ] T019 Run python -m pytest tests checks -q and python demo/demo.py 4 (R-LON-103 at 602.78). Never edit checks/. No guest names, emails, phones, or payment refs in logs or test names

**Checkpoint**: checks/ AC-1..AC-6 + governance green; demo scene 4 matches

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: After Foundational — MVP
- **US2 (Phase 4)**: After Foundational; surge example also needs US3 hold
- **US3 (Phase 5)**: After Foundational; uses US2 price_stay for hold totals
- **US4 (Phase 6)**: After US3 hold exists
- **US5 (Phase 7)**: After US3 confirm exists
- **Polish (Phase 8)**: After US1–US3 at minimum (full demo needs US2–US5)

### User Story Dependencies

- **US1 (P1)**: Independent after Phase 2
- **US2 (P2)**: Independent for 712.40 / 558.00; 759.89 needs US3
- **US3 (P1)**: After Phase 2; uses availability from T005 and pricing from US2
- **US4 (P2)**: After US3 hold
- **US5 (P2)**: After US3 confirm

### Within Each User Story

- Tests MUST fail before implementation
- Models/availability before services
- Story complete before raising priority of the next story unless parallel-marked

### Parallel Opportunities

- T001 and T002 after clone
- T003 and T004 in parallel; T005 after them
- T006 and T008 in parallel (different test files) after Phase 2
- T007 and T009 in parallel (search.py vs pricing.py)
- T013 and T015 in parallel after T011 (expiry vs cancel tests)
- T017 can start once Orchestrator signature is known; T018 after US3

---

## Parallel Example: User Story 1

```text
Task: "Failing AC-1 tests in tests/test_search.py"
Task: "Implement search_rooms and search_flights in src/reservation/search.py"
```

Wait until T006 fails, then T007.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup
2. Phase 2 Foundational
3. Phase 3 US1 search
4. STOP: `python -m pytest tests/test_search.py -q`

### Incremental Delivery

1. Setup + Foundational
2. US1 search (AC-1)
3. US2 pricing (AC-2) via pricing-agent
4. US3 hold/confirm (AC-3, AC-4) via booking-agent + payment keys
5. US4 expiry (AC-5)
6. US5 refund-once (AC-6)
7. Orchestrator + `python demo/demo.py 4`

### Parallel Team Strategy

1. Team completes Phase 1–2 together
2. Then: pricing-agent on US2, main agent on US1, booking-agent on US3 after availability exists
3. payment-agent only keys and mock usage; never stores card data

---

## Notes

- [P] = different files, no wait on incomplete sibling tasks
- [USn] maps to spec.md user stories
- Double-booking: one helper in src/reservation/availability.py for search and hold
- Double-refund: never mint a new idempotency key on repeat cancel; never refund on expire
- Do not edit checks/
- Use booking_id and guest_id only in logs, prompts, test names, and commit messages
- Next: /speckit.analyze
