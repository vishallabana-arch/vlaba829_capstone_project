# Public contract (docs/INTERFACE.md)

Do not change names. `python -m pytest checks -q` imports these.

## Exceptions (`reservation.errors`)

`NotAvailable`, `ApprovalRequired`, `InvalidTransition`, `NotFound`

## Search

```
search_rooms(store, location, check_in, check_out, guests, now) -> list[dict]
search_flights(store, origin, destination, on, seats, now) -> list[dict]
```

Dates: `datetime.date`. `now`: timezone-aware UTC datetime.

## Pricing

```
price_stay(store, room_id, check_in, check_out, tier, now) -> Quote
Quote.total: float
Quote.breakdown[*].step in [season, occupancy_surge, los_discount, tier_discount]
```

## Booking

```
BookingService(store, clock, payment)
.hold(item_type, item_id, guest_id, check_in, check_out) -> Booking
.confirm(booking_id, approved_by) -> Booking   # ApprovalRequired if approved_by falsy
.expire_holds() -> list[str]
.cancel(booking_id, approved_by) -> Booking    # .refund_id when refunded
.audit.entries -> list[dict]  keys: booking_id, from, to, at, actor
.payment  # MockPaymentGateway; .calls for assertions
```

Idempotency keys: `f"{booking_id}:authorize"`, `f"{booking_id}:capture"`, `f"{booking_id}:refund"`.

## Orchestrator

```
Orchestrator(store, clock, service).book_stay(StayRequest, approved_by=None) -> dict
status in {no_availability, awaiting_approval, confirmed}
```

Demo also reads `trace`, `booking_id`, `quote` (`total`, `currency`).

## Models

```
StayRequest(location, check_in, check_out, guests, guest_id)
```

Payment object is `reservation.payment.MockPaymentGateway` (provided).
