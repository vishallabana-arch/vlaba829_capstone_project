# Feature Specification: Reservation & Booking Orchestration

**Feature Branch**: `001-reservation`

**Created**: 2026-12-04

**Status**: Clarified

**Input**: User description: "Reservation & booking orchestration: guests search rooms and flights, get a dynamic price (season, occupancy surge, length-of-stay and tier discounts, in that order, values in docs/PRICING.md), and book through hold (15 min) -> pay -> confirm -> cancel with refund. Use AC-1..AC-6 from docs/ACCEPTANCE.md as Given/When/Then. Out of scope: real payments, loyalty points, UI."

## Clarifications

### Session 2026-12-04

- Q: Does the guest occupy the room on check-out night, and does an expired hold still block the room? → A: Check-out night is free. Only CONFIRMED and unexpired PENDING holds block. Expired holds and CANCELLED do not.
- Q: Which bookings count as active for occupancy surge? → A: CONFIRMED + unexpired PENDING holds occupying that night. Check-out night does not count.
- Q: Is a hold that is exactly 15 minutes old still active? → A: Expired at exactly 15 minutes (`now >= expires_at`). Still active at 14:59.
- Q: Who may approve a refund on cancel, and what happens if cancel is requested twice? → A: Named human `approved_by` required (same as confirm). Repeat cancel is idempotent: one refund, same refund id.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Search rooms and flights (Priority: P1)

A guest searches for a room stay or a flight. Only inventory that can actually serve the party for the full requested period is returned.

**Why this priority**: Search is the entry point; pricing and booking are useless if blocked or undersized inventory is offered.

**Independent Test**: Run the AC-1 searches against the published catalogue and seed bookings.

**Acceptance Scenarios** (AC-1):

1. **Given** valid dates and a guest count that rooms can sleep, **When** rooms are searched, **Then** only rooms available for the full stay range are returned. Seed check: Miami, 21–24 Dec 2026, 2 guests MUST return exactly R-MIA-102, R-MIA-103, R-MIA-104, R-MIA-105, R-MIA-106 and MUST NOT return R-MIA-101 (CONFIRMED overlap on 21–22 Dec).
2. **Given** the same catalogue, **When** Miami is searched for 4 guests from 23–25 Dec 2026, **Then** rooms that cannot sleep 4 (R-MIA-101) MUST NOT appear, and rooms that sleep 4 (including R-MIA-103 and R-MIA-104) MUST appear.
3. **Given** a room search, **When** check-in and check-out are the same calendar day, **Then** the search MUST be rejected as invalid (zero-night stay).
4. **Given** flights, **When** MIA→JFK on 20 Dec 2026 is searched for 1 seat, **Then** only FL-1001 is returned. **When** LHR→MIA on 27 Dec 2026 is searched for 1 seat, **Then** no flights are returned (sold out).

---

### User Story 2 - Quote a stay with ordered dynamic pricing (Priority: P2)

Before paying, the guest receives a stay total built in a fixed order from `docs/PRICING.md`: season, occupancy surge, length-of-stay discount, then tier discount. The quote shows that order and a single rounded total.

**Why this priority**: Price must be predictable and auditable before a hold. Independent of booking lifecycle.

**Independent Test**: Price the published worked examples and compare step order and totals.

**Acceptance Scenarios** (AC-2):

1. **Given** the published pricing rules, **When** a stay is priced, **Then** season, occupancy surge, LOS discount and tier discount are applied in that order.
2. **Given** R-MIA-104 (base 209), 21–24 Dec 2026, Platinum, **When** the stay is priced, **Then** the total MUST be 712.40 (209 × 1.30 × 3 nights = 815.10 → ×0.95 LOS → ×0.92 Platinum).
3. **Given** two additional unexpired holds on other Miami rooms for the same 21–24 Dec window, **When** R-MIA-104 is priced again for Platinum, **Then** the total MUST be 759.89 (nights 21 and 22 at 3/6 occupancy receive ×1.10 surge).
4. **Given** R-NYC-101, 10–12 Feb 2027, Member, **When** the stay is priced, **Then** the total MUST be 558.00 (off-season, no LOS, no tier discount).

---

### User Story 3 - Hold, pay, then confirm (Priority: P1)

A guest places a 15-minute hold so the item cannot be taken by someone else. Payment is authorized on hold. A named human approver confirms; confirmation captures payment. A second booking for a held or confirmed item is rejected.

**Why this priority**: This is the booking path.

**Independent Test**: Place a hold, attempt an overlapping hold, confirm with and without an approver.

**Acceptance Scenarios** (AC-3, AC-4):

1. **Given** an available item, **When** a hold is placed, **Then** status = PENDING and `expires_at` = now + 15 minutes (AC-3).
2. **Given** a held item, **When** a second booking targets overlapping dates on that item, **Then** it is rejected (no double-booking) (AC-4). Seed: hold R-LON-102 for 21–24 Dec; a hold for 23–26 Dec MUST fail; a hold starting on 24 Dec (the previous check-out) MUST succeed.
3. **Given** a CONFIRMED stay on R-MIA-101 over 20–23 Dec 2026, **When** a hold is attempted for 22–23 Dec, **Then** it is rejected (AC-4).
4. **Given** a PENDING hold, **When** confirm is requested without a named approver, **Then** confirmation is refused. **When** confirm is requested with a named approver, **Then** the booking becomes CONFIRMED and payment is captured.
5. **Given** a stay request with no approver, **When** the full book-stay flow runs, **Then** status is `awaiting_approval` and payment is authorized only. **When** the same request includes a named approver, **Then** status is `confirmed`.

---

### User Story 4 - Expire unpaid holds (Priority: P2)

Unpaid holds that outlive the hold window are cancelled and the inventory is released.

**Why this priority**: Protects yield. Can be tested without a successful confirm.

**Independent Test**: Advance time around 15 minutes, run the scheduler, search and attempt confirm.

**Acceptance Scenarios** (AC-5):

1. **Given** a PENDING hold with `now >= expires_at` (exactly 15 minutes or later; still PENDING at 14:59), **When** the scheduler runs, **Then** status = CANCELLED and inventory is released (the item appears in search again).
2. **Given** a hold that the scheduler has cancelled, **When** confirm is requested with a valid approver, **Then** the transition is refused.

---

### User Story 5 - Cancel with refund (Priority: P2)

A confirmed booking can be cancelled. Inventory is released and a refund is requested once, even if cancel is repeated.

**Why this priority**: Completes the lifecycle and prevents double refunds.

**Independent Test**: Confirm, cancel twice, assert one refund and that a new hold succeeds.

**Acceptance Scenarios** (AC-6):

1. **Given** a CONFIRMED booking, **When** cancel is requested with a named approver, **Then** status = CANCELLED, inventory is released, and a refund is requested.
2. **Given** that cancelled booking, **When** cancel is requested again, **Then** status stays CANCELLED, the refund identifier is unchanged, and refund is not requested a second time (idempotent).
3. **Given** a CONFIRMED booking, **When** cancel is requested without a named approver, **Then** cancel is refused.

---

### Edge Cases

- Zero-night or inverted stay dates MUST be rejected.
- Check-out night MUST NOT occupy the room; adjacent stays that only meet on that day MUST both be allowed.
- Expired PENDING holds and CANCELLED bookings MUST NOT block search or new holds. Only CONFIRMED stays and unexpired PENDING holds block overlapping nights.
- A hold is active while `now < expires_at` and expired when `now >= expires_at` (exactly 15 minutes is expired; 14:59 is still active).
- Confirm of an expired hold MUST be refused.
- Confirm and refund-on-cancel MUST be refused without a named human approver; the system MUST NOT invent a default name.
- Repeat cancel MUST NOT issue a second refund (AC-6 idempotent).
- Allowed status paths only: PENDING → CONFIRMED → CANCELLED, or PENDING → CANCELLED.
- Guest names, emails, phones and payment references MUST NOT appear in logs, prompts, test names or commit messages; use `booking_id` and `guest_id` only.
- Sold-out flights MUST NOT appear in search.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST return only rooms that match location, sleep the requested guest count, and are free for every occupied night of the stay. Occupied nights are `[check_in, check_out)` — the check-out date is not occupied. Only CONFIRMED stays and unexpired PENDING holds block those nights; expired holds and CANCELLED bookings MUST NOT (AC-1).
- **FR-002**: The system MUST return only flights that match origin, destination and departure date and have at least the requested seats (AC-1).
- **FR-003**: The system MUST reject a room stay whose check-in is not strictly before check-out (AC-1).
- **FR-004**: The system MUST price a stay in this order: season, occupancy surge, length-of-stay discount, tier discount, and MUST expose that order on the quote (AC-2, `docs/PRICING.md`).
- **FR-005**: Nightly rate MUST be `base × season(night) × surge(occupancy that night)`. Stay total MUST be `sum(nightly) × (1 − LOS) × (1 − tier)` (AC-2).
- **FR-006**: Season MUST be holiday peak 18 Dec–3 Jan ×1.30 (wraps year end), spring 1 Mar–30 Apr ×1.10, otherwise ×1.00. Ranges are inclusive.
- **FR-007**: Occupancy surge MUST be ×1.10 at occupancy ≥ 0.5 and ×1.25 at occupancy ≥ 0.8. Occupancy MUST be (CONFIRMED bookings plus unexpired PENDING holds occupying that night at the property) ÷ rooms at that property. Check-out night MUST NOT count. Expired holds and CANCELLED MUST NOT count.
- **FR-008**: Length-of-stay MUST take the largest matching band only: ≥ 3 nights −5%, ≥ 7 nights −12%. Tier MUST be Member 0%, Silver 2%, Gold 5%, Platinum 8%, Titanium 10%, Ambassador 12%.
- **FR-009**: The stay total MUST be rounded once, half-up, to 2 decimal places after all four adjustments (`docs/PRICING.md`).
- **FR-010**: Hold MUST create PENDING with `expires_at` = now + 15 minutes. The hold is active while `now < expires_at` and expired when `now >= expires_at` (exactly 15 minutes is expired) (AC-3).
- **FR-011**: Hold MUST reject a second overlapping booking on a held or confirmed item. A new stay that begins on the previous stay’s check-out date MUST be allowed (AC-4).
- **FR-012**: The scheduler MUST cancel PENDING holds where `now >= expires_at` and MUST release inventory. Holds with `now < expires_at` MUST be left untouched (AC-5).
- **FR-013**: Confirm MUST require a named human `approved_by` (any non-empty string such as `duty.manager`; no separate role hierarchy) and MUST refuse a missing or empty value. Confirm of an expired hold MUST be an invalid transition.
- **FR-014**: Confirm of a valid PENDING hold MUST move the booking to CONFIRMED and MUST capture the previously authorized payment.
- **FR-015**: Cancel of a CONFIRMED booking MUST require the same named human `approved_by` rule as confirm, MUST set CANCELLED, MUST release inventory, and MUST request a refund (AC-6).
- **FR-016**: Repeat cancel MUST succeed as CANCELLED, MUST return the same refund identifier, and MUST NOT request refund again (AC-6).
- **FR-017**: Booking states MUST be only PENDING → CONFIRMED → CANCELLED, or PENDING → CANCELLED.
- **FR-018**: Every payment operation MUST carry an idempotency key derived from `booking_id` plus the operation (authorize, capture, refund).
- **FR-019**: Every state transition MUST write an audit entry with `booking_id`, `from`, `to`, `at`, and `actor`.
- **FR-020**: Orchestrated book-stay without approver MUST authorize, leave PENDING, and report `awaiting_approval`. With a named approver it MUST confirm and report `confirmed`. With no available room it MUST report `no_availability`.
- **FR-021**: The system MUST NOT process real card payments, award loyalty points, or present a user interface.
- **FR-022**: The system MUST NOT emit guest contact details or raw payment references in logs, prompts, test names or commit messages.

### Key Entities

- **Guest**: Identified by `guest_id` and a loyalty tier used only for the pricing discount (points are out of scope).
- **Room**: Location, capacity, base nightly rate; identified by `room_id`.
- **Flight**: Origin, destination, departure date, fare, remaining seats; identified by `flight_id`.
- **Booking**: Hold or reservation of a room or flight. Status PENDING, CONFIRMED or CANCELLED. Occupies nights from check-in inclusive through the night before check-out. Carries `booking_id`, expiry (holds), stay total, optional refund identifier.
- **Quote**: Stay price with a numeric total and ordered breakdown steps `season`, `occupancy_surge`, `los_discount`, `tier_discount`.
- **Payment authorization**: Mock authorize → capture → refund; no card data.
- **Audit entry**: `booking_id`, `from`, `to`, `at`, `actor`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The Miami 21–24 Dec 2026, 2-guest search returns exactly the five rooms that are free for the full stay (AC-1).
- **SC-002**: A 4-guest Miami search starting on another booking’s check-out day includes rooms that fit 4 and excludes rooms that do not (AC-1).
- **SC-003**: Same-day room stays are refused; sold-out flights never appear (AC-1).
- **SC-004**: R-MIA-104 Platinum 21–24 Dec 2026 totals 712.40 with steps in the required order; the same stay totals 759.89 when occupancy hits the 50% surge band; an off-season Member 2-night NYC stay totals 558.00 (AC-2).
- **SC-005**: A new hold is PENDING and expires 15 minutes after it is placed (AC-3).
- **SC-006**: A second overlapping booking on a held or confirmed item is rejected (AC-4).
- **SC-007**: An unpaid PENDING hold is still active at 14:59 and is cancelled by the scheduler at exactly 15 minutes (`now >= expires_at`); the item can then be searched and held again (AC-5).
- **SC-008**: Cancelling a confirmed stay with a named approver releases inventory and refunds exactly once even if cancel is repeated (same refund id) (AC-6).
- **SC-009**: Confirm and refund-on-cancel never proceed without a named human `approved_by`; any non-empty name is sufficient (no distinct refund-only role).
- **SC-010**: Every status change leaves an audit trail of from/to/actor for that `booking_id`.

## Assumptions

- Pricing numbers, season windows, surge bands, LOS bands, tier percents and the 712.40 worked example come from `docs/PRICING.md`.
- AC-1..AC-6 wording comes from `docs/ACCEPTANCE.md`; seed identifiers (rooms, flights, dates, totals) come from the published synthetic catalogue so those scenarios are testable.
- Currency is USD.
- Payment is a mock authorize / capture / refund path. No real processor, no card data.
- Loyalty points earn/burn and any guest-facing UI are out of scope.
- Catalogue access is through a fresh copy of the published store for each operation.
- Public operation names follow the published interface contract so acceptance checks can verify behaviour without editing those checks.
- Clock time is injected so hold expiry can be tested by advancing time.
- Flight search is in scope for AC-1; the end-to-end book-stay path is rooms.
