"""Hold → confirm → cancel lifecycle (AC-3..AC-6)."""
from __future__ import annotations

from datetime import timedelta

from reservation.availability import as_dt, is_expired_hold, item_blocked, stay_nights
from reservation.errors import ApprovalRequired, InvalidTransition, NotAvailable, NotFound
from reservation.models import Booking
from reservation.pricing import price_stay


def _key(booking_id: str, operation: str) -> str:
    return f"{booking_id}:{operation}"


class AuditLog:
    def __init__(self):
        self.entries: list[dict] = []

    def record(self, booking_id, frm, to, at, actor):
        self.entries.append(
            {"booking_id": booking_id, "from": frm, "to": to, "at": at, "actor": actor}
        )


class BookingService:
    def __init__(self, store, clock, payment):
        self.store = store
        self.clock = clock
        self.payment = payment
        self.audit = AuditLog()

    def _hold_minutes(self) -> int:
        return int(self.store.pricing_rules.get("hold_minutes", 15))

    def _to_booking(self, rec: dict) -> Booking:
        return Booking(
            booking_id=rec["booking_id"],
            status=rec["status"],
            expires_at=as_dt(rec.get("expires_at")),
            total=float(rec.get("total") or 0),
            refund_id=rec.get("refund_id"),
            payment_ref=rec.get("payment_ref"),
            auth_ref=rec.get("auth_ref"),
            item_type=rec.get("item_type"),
            item_id=rec.get("item_id"),
            guest_id=rec.get("guest_id"),
        )

    def _require(self, booking_id: str) -> dict:
        rec = self.store.get("bookings", booking_id)
        if rec is None:
            raise NotFound(booking_id)
        return rec

    def _require_approver(self, approved_by):
        if not approved_by:
            raise ApprovalRequired("named approved_by is required")

    def _tier(self, guest_id: str) -> str:
        guest = self.store.get("guests", guest_id) or {}
        return guest.get("tier", "Member")

    def hold(self, item_type, item_id, guest_id, check_in, check_out) -> Booking:
        stay_nights(check_in, check_out)
        now = self.clock.now()
        if item_blocked(self.store, item_type, item_id, check_in, check_out, now):
            raise NotAvailable(f"{item_id} not available")
        total = 0.0
        currency = self.store.pricing_rules.get("currency", "USD")
        if item_type == "room":
            quote = price_stay(self.store, item_id, check_in, check_out, self._tier(guest_id), now)
            total = quote.total
            currency = quote.currency
        booking_id = self.store.next_id("bookings", "B-")
        expires_at = now + timedelta(minutes=self._hold_minutes())
        rec = {
            "booking_id": booking_id,
            "item_type": item_type,
            "item_id": item_id,
            "guest_id": guest_id,
            "check_in": check_in.isoformat() if hasattr(check_in, "isoformat") else check_in,
            "check_out": check_out.isoformat() if hasattr(check_out, "isoformat") else check_out,
            "status": "PENDING",
            "created_at": now.isoformat(),
            "expires_at": expires_at,
            "total": total,
            "auth_ref": None,
            "payment_ref": None,
            "refund_id": None,
        }
        self.store.insert("bookings", rec)
        auth = self.payment.authorize(booking_id, total, currency, _key(booking_id, "authorize"))
        rec["auth_ref"] = auth.get("auth_ref")
        self.audit.record(booking_id, None, "PENDING", now, guest_id)
        return self._to_booking(rec)

    def confirm(self, booking_id, approved_by) -> Booking:
        self._require_approver(approved_by)
        rec = self._require(booking_id)
        now = self.clock.now()
        if rec["status"] != "PENDING" or is_expired_hold(rec, now):
            raise InvalidTransition(f"{booking_id} cannot be confirmed")
        cap = self.payment.capture(rec["auth_ref"], _key(booking_id, "capture"))
        rec["status"] = "CONFIRMED"
        rec["expires_at"] = None
        rec["payment_ref"] = cap.get("payment_ref")
        rec["approved_by"] = approved_by
        self.store.update(
            "bookings",
            booking_id,
            **{k: rec[k] for k in ("status", "expires_at", "payment_ref", "approved_by")},
        )
        self.audit.record(booking_id, "PENDING", "CONFIRMED", now, approved_by)
        return self._to_booking(rec)

    def expire_holds(self) -> list[str]:
        now = self.clock.now()
        cancelled: list[str] = []
        for rec in list(self.store.all("bookings")):
            if rec.get("status") != "PENDING" or not is_expired_hold(rec, now):
                continue
            rec["status"] = "CANCELLED"
            self.store.update("bookings", rec["booking_id"], status="CANCELLED")
            self.audit.record(rec["booking_id"], "PENDING", "CANCELLED", now, "scheduler")
            cancelled.append(rec["booking_id"])
        return cancelled

    def cancel(self, booking_id, approved_by) -> Booking:
        rec = self._require(booking_id)
        now = self.clock.now()
        if rec["status"] == "CANCELLED" and rec.get("refund_id"):
            self._require_approver(approved_by)
            return self._to_booking(rec)
        self._require_approver(approved_by)
        if rec["status"] == "PENDING":
            rec["status"] = "CANCELLED"
            self.store.update("bookings", booking_id, status="CANCELLED")
            self.audit.record(booking_id, "PENDING", "CANCELLED", now, approved_by)
            return self._to_booking(rec)
        if rec["status"] != "CONFIRMED":
            raise InvalidTransition(f"{booking_id} cannot be cancelled")
        refund = self.payment.refund(
            rec.get("payment_ref"),
            booking_id,
            float(rec.get("total") or 0),
            _key(booking_id, "refund"),
        )
        rec["status"] = "CANCELLED"
        rec["refund_id"] = refund.get("refund_id")
        rec["approved_by"] = approved_by
        self.store.update(
            "bookings",
            booking_id,
            status="CANCELLED",
            refund_id=rec["refund_id"],
            approved_by=approved_by,
        )
        self.audit.record(booking_id, "CONFIRMED", "CANCELLED", now, approved_by)
        return self._to_booking(rec)
