# Bugbot review rules — reservation capstone

Flag as blocking:
- Any booking state change that does not write an audit entry.
- confirm() or refund paths that run without a non-empty approved_by.
- Payment calls without an idempotency key, or keys that are not derived from booking_id + operation.
- datetime.now() / time.time() inside src/reservation (must use the injected clock).
- Logging, printing or test names containing guest names, e-mails, phone numbers or payment refs.
- Reads from data/pii/.
- Availability checks and inserts that are not atomic (double-booking risk).
- Edits to checks/.
