# Submission note — ambiguities, spec, and one guardrail

Capstone 1 (reservation & booking). Spec: `specs/001-reservation/spec.md` (Clarified). Identifiers only: `booking_id`, `guest_id`, `room_id`.

## Three ambiguities and how they were resolved

**1. Does the check-out night block the room?**  
Unresolved, search and hold would disagree: a stay 21–24 Dec might occupy the 24th, so a new stay starting that morning would be refused.  
**Resolved:** occupied nights are half-open `[check_in, check_out)`. Check-out morning is free. Only CONFIRMED stays and unexpired PENDING holds block; expired holds and CANCELLED do not (`spec.md` Q1).

**2. Is a hold exactly 15 minutes old still active?**  
Unresolved, `expire_holds()` and confirm would flap at the boundary (`now == expires_at`).  
**Resolved:** active while `now < expires_at`; expired when `now >= expires_at`. Exactly 15:00 is expired; 14:59 is still PENDING (`spec.md` Q3).

**3. Which bookings count toward occupancy surge?**  
Unresolved, nightly rate would change depending on whether CANCELLED rows or expired holds inflated occupancy.  
**Resolved:** occupancy = (CONFIRMED + unexpired PENDING occupying that night at the property) ÷ rooms at the property. Check-out night does not count (`spec.md` Q2). That is why R-MIA-104 Platinum 21–24 Dec is 712.40 with seed occupancy, and 759.89 when two extra Miami holds push nights 21–22 to 3/6 (≥ 0.5 → ×1.10).

## Two ambiguities a correct spec resolves — with tests

**Check-out night (half-open).**  
- Search: `tests/test_search.py::test_ac1_checkout_day_is_free_and_occupancy_respected` — Miami 23–25 Dec, 4 guests. Seed CONFIRMED B-0001 on R-MIA-101 ends 23 Dec; that checkout morning is not occupied (R-MIA-101 is still omitted because it sleeps 2, not because of overlap).  
- Booking: `tests/test_booking.py::test_ac4_no_double_booking` — hold R-LON-102 for 21–24 Dec; overlap 23–26 Dec raises `NotAvailable`; a stay **starting on the 24th** (the previous check-out) is PENDING.

**Hold at 15 minutes (not still active).** Proved with the injected clock, not `datetime.now()`:  
- `test_ac5_hold_still_active_at_14_59` — 14m59s: still PENDING, overlapping hold rejected.  
- `test_ac5_hold_expired_at_exactly_15_00` — `now == expires_at`: scheduler cancels, room is searchable and holdable, confirm raises `InvalidTransition`, no refund.  
- `test_ac5_hold_expired_at_15_01` — 15m01s: also cancelled and released.

## One guardrail that stopped the agent

**MCP approval hook on refund (and capture).**  
`.cursor/hooks.json` runs `hooks/approval_gate.py` on `beforeMCPExecution` with `failClosed: true`. Tools `capture` and `refund` on `marriott-payment-mock` are denied unless that `booking_id` is in `approvals/approved.json` with a named `approved_by` and the operation listed. The deny payload tells the agent to ask the human and **not retry**. Authorize is allowed (funds on hold only). That matches the constitution: confirm and refund-on-cancel never proceed without a named approver; the agent cannot silently capture or refund through MCP.

(Related rails we did not cross: `checks/` is read-only; `.cursorignore` and the constitution forbid reading `data/pii/`; Bugbot flags guest contact and payment refs in logs and test names.)
