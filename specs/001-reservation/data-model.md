# Data model: Reservation & Booking Orchestration

Source of truth for catalogue: `seed.get_store(1)` collections `rooms`, `flights`, `guests`, `bookings`, plus `pricing_rules`.

## Room

- `room_id`, `location`, `room_type`, `base_rate`, `max_occupancy`, currency implied USD
- Occupied nights: `[check_in, check_out)` of blocking bookings on that `room_id`

## Flight

- `flight_id`, `origin`, `destination`, `depart_at`, `fare`, `seats_available`
- Search match: origin, destination, departure **date**, `seats_available >= seats`

## Guest

- `guest_id`, `tier` (Member, Silver, Gold, Platinum, Titanium, Ambassador)
- Contact fields exist in `data/pii/` and MUST NOT be read

## Booking (store record + `reservation.models.Booking`)

| Field | Notes |
|-------|--------|
| booking_id | `store.next_id("bookings", "B-")` |
| item_type | `room` or `flight` |
| item_id | room_id or flight_id |
| guest_id | |
| check_in / check_out | `date`; nights `[check_in, check_out)` |
| status | PENDING, CONFIRMED, CANCELLED |
| created_at | clock.now() |
| expires_at | hold: now + hold_minutes; else null |
| total | rounded stay total |
| auth_ref | from authorize |
| payment_ref | from capture (confirm) |
| refund_id | from refund (cancel CONFIRMED) |
| approved_by | last human actor |

### Transitions

```text
(none) --hold--> PENDING --confirm(approved_by)--> CONFIRMED --cancel(approved_by)--> CANCELLED
PENDING --expire_holds or cancel--> CANCELLED
```

Invalid: confirm expired/non-PENDING; confirm/cancel without `approved_by`.

## Quote

- `total: float` (2 dp half-up)
- `currency: str` (USD)
- `breakdown: list[BreakdownStep]` with `.step` in order `season`, `occupancy_surge`, `los_discount`, `tier_discount`

## StayRequest

- `location`, `check_in`, `check_out`, `guests`, `guest_id`

## Audit entry

- `booking_id`, `from`, `to`, `at` (clock), `actor` (guest_id on hold, `approved_by` on confirm/cancel, `scheduler` on expire)

## Occupancy (surge)

`count(blocking bookings at location occupying that night) / count(rooms at location)`

Bands: < 0.5 → 1.0; ≥ 0.5 → 1.10; ≥ 0.8 → 1.25.

## Validation

- Room stay: `check_in < check_out` else `ValueError`
- Overlap of blocking bookings on same item → `NotAvailable`
- Missing booking → `NotFound`
- Falsy `approved_by` on confirm / refund-on-cancel → `ApprovalRequired`
