# Interface contract (what the acceptance checks import)

Build these with Spec Kit + Cursor Agent. Names and signatures are fixed so
`python -m pytest checks -q` can verify AC-1..AC-6 against YOUR implementation.
Internals, file splits and extra modules are up to you and your spec.

| Module | Must provide |
|---|---|
| `reservation.errors` | `NotAvailable`, `ApprovalRequired`, `InvalidTransition`, `NotFound` (exceptions) |
| `reservation.search` | `search_rooms(store, location, check_in, check_out, guests, now) -> list[dict]` (room records) |
|  | `search_flights(store, origin, destination, on, seats, now) -> list[dict]` |
| `reservation.pricing` | `price_stay(store, room_id, check_in, check_out, tier, now) -> Quote` with `.total: float` and `.breakdown: list` whose items have `.step` in order `season, occupancy_surge, los_discount, tier_discount` |
| `reservation.booking` | `BookingService(store, clock, payment)` with |
|  | `.hold(item_type, item_id, guest_id, check_in, check_out) -> Booking` (`.booking_id`, `.status`, `.expires_at`, `.total`) |
|  | `.confirm(booking_id, approved_by) -> Booking` (raises `ApprovalRequired` if `approved_by` is falsy) |
|  | `.expire_holds() -> list[str]` (booking ids it cancelled) |
|  | `.cancel(booking_id, approved_by) -> Booking` (`.refund_id` for refunded bookings) |
|  | `.audit.entries -> list[dict]` with keys `booking_id, from, to, at, actor` |
| `reservation.orchestrator` | `Orchestrator(store, clock, service).book_stay(StayRequest, approved_by=None) -> dict` with `status` in `no_availability, awaiting_approval, confirmed` |
| `reservation.models` | `StayRequest(location, check_in, check_out, guests, guest_id)` |

Dates are `datetime.date`; `now` and clock times are timezone-aware `datetime` (UTC).
The payment object is `reservation.payment.MockPaymentGateway` (provided). Do not edit `checks/`.
