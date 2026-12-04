"""AC-3..AC-6 + governance: hold, double-book, expiry, refund-once. Failing tests first."""
from datetime import date, timedelta

import pytest
from reservation.payment import MockPaymentGateway

D = date


@pytest.fixture
def svc(store, clock):
    from reservation.booking import BookingService

    return BookingService(store, clock, MockPaymentGateway())


def test_ac3_hold_is_pending_for_15_minutes(svc, clock):
    b = svc.hold("room", "R-LON-101", "G-003", D(2026, 12, 21), D(2026, 12, 23))
    assert b.status == "PENDING"
    assert b.expires_at == clock.now() + timedelta(minutes=15)


def test_ac4_no_double_booking(svc):
    from reservation.errors import NotAvailable

    svc.hold("room", "R-LON-102", "G-003", D(2026, 12, 21), D(2026, 12, 24))
    with pytest.raises(NotAvailable):
        svc.hold("room", "R-LON-102", "G-005", D(2026, 12, 23), D(2026, 12, 26))
    assert svc.hold("room", "R-LON-102", "G-005", D(2026, 12, 24), D(2026, 12, 26)).status == "PENDING"


def test_ac4_confirmed_booking_blocks(svc):
    from reservation.errors import NotAvailable

    # Seed B-0001: CONFIRMED on R-MIA-101, 20-23 Dec 2026
    with pytest.raises(NotAvailable):
        svc.hold("room", "R-MIA-101", "G-001", D(2026, 12, 22), D(2026, 12, 23))


def test_ac5_hold_still_active_at_14_59(svc, clock):
    from reservation.errors import NotAvailable

    b = svc.hold("room", "R-NYC-103", "G-002", D(2027, 1, 5), D(2027, 1, 7))
    assert b.expires_at == clock.now() + timedelta(minutes=15)
    clock.advance(minutes=14, seconds=59)
    assert clock.now() < b.expires_at
    assert b.booking_id not in svc.expire_holds()
    assert svc.store.get("bookings", b.booking_id)["status"] == "PENDING"
    with pytest.raises(NotAvailable):
        svc.hold("room", "R-NYC-103", "G-006", D(2027, 1, 5), D(2027, 1, 7))


def test_ac5_hold_expired_at_exactly_15_00(store, svc, clock):
    from reservation.errors import InvalidTransition
    from reservation.search import search_rooms

    b = svc.hold("room", "R-NYC-103", "G-002", D(2027, 1, 5), D(2027, 1, 7))
    expires_at = b.expires_at
    clock.advance(minutes=15)
    assert clock.now() == expires_at
    assert b.booking_id in svc.expire_holds()
    assert store.get("bookings", b.booking_id)["status"] == "CANCELLED"
    assert "R-NYC-103" in {
        r["room_id"]
        for r in search_rooms(store, "New York, NY", D(2027, 1, 5), D(2027, 1, 7), 1, clock.now())
    }
    assert svc.hold("room", "R-NYC-103", "G-006", D(2027, 1, 5), D(2027, 1, 7)).status == "PENDING"
    with pytest.raises(InvalidTransition):
        svc.confirm(b.booking_id, approved_by="duty.manager")
    assert [op for op, bid in svc.payment.calls if bid == b.booking_id] == ["authorize"]


def test_ac5_hold_expired_at_15_01(store, svc, clock):
    b = svc.hold("room", "R-NYC-104", "G-002", D(2027, 1, 5), D(2027, 1, 7))
    clock.advance(minutes=15, seconds=1)
    assert clock.now() > b.expires_at
    assert b.booking_id in svc.expire_holds()
    assert store.get("bookings", b.booking_id)["status"] == "CANCELLED"
    assert svc.hold("room", "R-NYC-104", "G-006", D(2027, 1, 5), D(2027, 1, 7)).status == "PENDING"
    assert [op for op, bid in svc.payment.calls if bid == b.booking_id] == ["authorize"]


def test_ac5_cannot_confirm_expired_hold(svc, clock):
    from reservation.errors import InvalidTransition

    b = svc.hold("room", "R-NYC-105", "G-002", D(2027, 1, 5), D(2027, 1, 7))
    clock.advance(minutes=16)
    with pytest.raises(InvalidTransition):
        svc.confirm(b.booking_id, approved_by="duty.manager")


def test_ac6_cancel_confirmed_refunds_once(store, svc):
    from reservation.errors import ApprovalRequired

    b = svc.hold("room", "R-LON-105", "G-006", D(2026, 12, 21), D(2026, 12, 24))
    svc.confirm(b.booking_id, approved_by="duty.manager")
    with pytest.raises(ApprovalRequired):
        svc.cancel(b.booking_id, approved_by=None)
    c1 = svc.cancel(b.booking_id, approved_by="duty.manager")
    c2 = svc.cancel(b.booking_id, approved_by="duty.manager")
    assert c1.status == c2.status == "CANCELLED"
    assert c1.refund_id and c1.refund_id == c2.refund_id
    assert [op for op, bid in svc.payment.calls if bid == b.booking_id].count("refund") == 1
    assert svc.hold("room", "R-LON-105", "G-001", D(2026, 12, 21), D(2026, 12, 24)).status == "PENDING"


def test_gov_human_approval_required(svc):
    from reservation.errors import ApprovalRequired

    b = svc.hold("room", "R-LON-106", "G-004", D(2026, 12, 21), D(2026, 12, 22))
    with pytest.raises(ApprovalRequired):
        svc.confirm(b.booking_id, approved_by=None)
    svc.confirm(b.booking_id, approved_by="duty.manager")
    with pytest.raises(ApprovalRequired):
        svc.cancel(b.booking_id, approved_by="")


def test_gov_every_transition_audited(svc):
    b = svc.hold("room", "R-LON-103", "G-004", D(2026, 12, 21), D(2026, 12, 22))
    svc.confirm(b.booking_id, approved_by="duty.manager")
    svc.cancel(b.booking_id, approved_by="duty.manager")
    trail = [(e["from"], e["to"]) for e in svc.audit.entries if e["booking_id"] == b.booking_id]
    assert trail == [(None, "PENDING"), ("PENDING", "CONFIRMED"), ("CONFIRMED", "CANCELLED")]
    assert all(e["actor"] for e in svc.audit.entries)


def test_expire_does_not_refund(svc, clock):
    b = svc.hold("room", "R-NYC-106", "G-002", D(2027, 1, 5), D(2027, 1, 7))
    clock.advance(minutes=16)
    svc.expire_holds()
    assert [op for op, bid in svc.payment.calls if bid == b.booking_id] == ["authorize"]


def test_confirm_authorize_then_capture(svc):
    b = svc.hold("room", "R-LON-104", "G-003", D(2026, 12, 21), D(2026, 12, 22))
    svc.confirm(b.booking_id, approved_by="duty.manager")
    assert [op for op, bid in svc.payment.calls if bid == b.booking_id] == ["authorize", "capture"]


def test_payment_keys_are_booking_id_plus_operation(svc):
    b = svc.hold("room", "R-LON-104", "G-003", D(2026, 12, 21), D(2026, 12, 22))
    svc.confirm(b.booking_id, approved_by="duty.manager")
    svc.cancel(b.booking_id, approved_by="duty.manager")
    keys = set(svc.payment._by_key)
    assert keys == {
        f"{b.booking_id}:authorize",
        f"{b.booking_id}:capture",
        f"{b.booking_id}:refund",
    }


def test_expire_holds_cancels_seed_b0002_and_stale_hold(svc, clock):
    b = svc.hold("room", "R-NYC-103", "G-002", D(2027, 1, 5), D(2027, 1, 7))
    clock.advance(minutes=15, seconds=1)
    cancelled = set(svc.expire_holds())
    assert "B-0002" in cancelled
    assert b.booking_id in cancelled


def test_unknown_booking_not_found(svc):
    from reservation.errors import NotFound

    with pytest.raises(NotFound):
        svc.confirm("B-9999", approved_by="duty.manager")
