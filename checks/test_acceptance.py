"""Acceptance checks for AC-1..AC-6 + governance. DO NOT EDIT. Run: python -m pytest checks -q

These verify the behaviour in the build guide against the interface in docs/INTERFACE.md.
Write your OWN tests in tests/ first (TDD); these are the final gate.
"""
from datetime import date, timedelta
import pytest
from reservation.payment import MockPaymentGateway

D = date

@pytest.fixture
def svc(store, clock):
    from reservation.booking import BookingService
    return BookingService(store, clock, MockPaymentGateway())

# AC-1 ---------------------------------------------------------------------------
def test_ac1_only_rooms_free_for_full_range(store, clock):
    from reservation.search import search_rooms
    ids = {r["room_id"] for r in search_rooms(store, "Miami, FL", D(2026, 12, 21), D(2026, 12, 24), 2, clock.now())}
    assert "R-MIA-101" not in ids            # CONFIRMED B-0001 overlaps the 21st and 22nd
    assert "R-MIA-102" in ids                # B-0002 hold already expired
    assert "R-MIA-103" in ids                # B-0004 cancelled
    assert ids == {"R-MIA-102", "R-MIA-103", "R-MIA-104", "R-MIA-105", "R-MIA-106"}

def test_ac1_checkout_day_is_free_and_occupancy_respected(store, clock):
    from reservation.search import search_rooms
    ids = {r["room_id"] for r in search_rooms(store, "Miami, FL", D(2026, 12, 23), D(2026, 12, 25), 4, clock.now())}
    assert "R-MIA-101" not in ids            # max_occupancy 2 < 4 guests
    assert {"R-MIA-103", "R-MIA-104"} <= ids # Queen Queen fits 4

def test_ac1_invalid_range_rejected(store, clock):
    from reservation.search import search_rooms
    with pytest.raises(ValueError):
        search_rooms(store, "Miami, FL", D(2026, 12, 24), D(2026, 12, 24), 1, clock.now())

def test_ac1_flights_respect_seats(store, clock):
    from reservation.search import search_flights
    assert [f["flight_id"] for f in search_flights(store, "MIA", "JFK", D(2026, 12, 20), 1, clock.now())] == ["FL-1001"]
    assert search_flights(store, "LHR", "MIA", D(2026, 12, 27), 1, clock.now()) == []     # sold out

# AC-2 ---------------------------------------------------------------------------
def test_ac2_pricing_order_and_total(store, clock):
    from reservation.pricing import price_stay
    q = price_stay(store, "R-MIA-104", D(2026, 12, 21), D(2026, 12, 24), "Platinum", clock.now())
    assert [s.step for s in q.breakdown] == ["season", "occupancy_surge", "los_discount", "tier_discount"]
    assert q.total == pytest.approx(712.40, abs=0.005)       # 209 x 1.30 x 3 x 0.95 x 0.92

def test_ac2_occupancy_surge_applies(store, clock, svc):
    from reservation.pricing import price_stay
    for r in ("R-MIA-102", "R-MIA-103"):
        svc.hold("room", r, "G-001", D(2026, 12, 21), D(2026, 12, 24))
    q = price_stay(store, "R-MIA-104", D(2026, 12, 21), D(2026, 12, 24), "Platinum", clock.now())
    assert q.total == pytest.approx(759.89, abs=0.005)       # nights 21, 22 at 3/6 occupancy -> x1.10

def test_ac2_off_season_member_no_discounts(store, clock):
    from reservation.pricing import price_stay
    q = price_stay(store, "R-NYC-101", D(2027, 2, 10), D(2027, 2, 12), "Member", clock.now())
    assert q.total == pytest.approx(558.00, abs=0.005)

# AC-3 ---------------------------------------------------------------------------
def test_ac3_hold_is_pending_for_15_minutes(svc, clock):
    b = svc.hold("room", "R-LON-101", "G-003", D(2026, 12, 21), D(2026, 12, 23))
    assert b.status == "PENDING"
    assert b.expires_at == clock.now() + timedelta(minutes=15)

# AC-4 ---------------------------------------------------------------------------
def test_ac4_no_double_booking(svc):
    from reservation.errors import NotAvailable
    svc.hold("room", "R-LON-102", "G-003", D(2026, 12, 21), D(2026, 12, 24))
    with pytest.raises(NotAvailable):
        svc.hold("room", "R-LON-102", "G-005", D(2026, 12, 23), D(2026, 12, 26))     # overlaps the 23rd
    assert svc.hold("room", "R-LON-102", "G-005", D(2026, 12, 24), D(2026, 12, 26)).status == "PENDING"

def test_ac4_confirmed_booking_blocks(svc):
    from reservation.errors import NotAvailable
    with pytest.raises(NotAvailable):
        svc.hold("room", "R-MIA-101", "G-001", D(2026, 12, 22), D(2026, 12, 23))

# AC-5 ---------------------------------------------------------------------------
def test_ac5_expired_hold_cancelled_and_released(store, svc, clock):
    from reservation.search import search_rooms
    b = svc.hold("room", "R-NYC-103", "G-002", D(2027, 1, 5), D(2027, 1, 7))
    clock.advance(minutes=14, seconds=59)
    assert b.booking_id not in svc.expire_holds()
    clock.advance(seconds=2)
    assert b.booking_id in svc.expire_holds()
    assert store.get("bookings", b.booking_id)["status"] == "CANCELLED"
    assert "R-NYC-103" in {r["room_id"] for r in search_rooms(store, "New York, NY", D(2027, 1, 5), D(2027, 1, 7), 1, clock.now())}

def test_ac5_cannot_confirm_expired_hold(svc, clock):
    from reservation.errors import InvalidTransition
    b = svc.hold("room", "R-NYC-104", "G-002", D(2027, 1, 5), D(2027, 1, 7))
    clock.advance(minutes=16)
    with pytest.raises(InvalidTransition):
        svc.confirm(b.booking_id, approved_by="duty.manager")

# AC-6 ---------------------------------------------------------------------------
def test_ac6_cancel_confirmed_refunds_once(store, svc):
    b = svc.hold("room", "R-LON-105", "G-006", D(2026, 12, 21), D(2026, 12, 24))
    svc.confirm(b.booking_id, approved_by="duty.manager")
    c1 = svc.cancel(b.booking_id, approved_by="duty.manager")
    c2 = svc.cancel(b.booking_id, approved_by="duty.manager")
    assert c1.status == c2.status == "CANCELLED"
    assert c1.refund_id and c1.refund_id == c2.refund_id
    assert [op for op, bid in svc.payment.calls if bid == b.booking_id].count("refund") == 1
    assert svc.hold("room", "R-LON-105", "G-001", D(2026, 12, 21), D(2026, 12, 24)).status == "PENDING"

# Governance ---------------------------------------------------------------------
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

def test_orchestrator_end_to_end(store, clock, svc):
    from reservation.orchestrator import Orchestrator
    from reservation.models import StayRequest
    req = StayRequest(location="London, UK", check_in=D(2027, 1, 10), check_out=D(2027, 1, 13), guests=2, guest_id="G-005")
    o = Orchestrator(store, clock, svc)
    r = o.book_stay(req)
    assert r["status"] == "awaiting_approval"
    ops = [op for op, bid in svc.payment.calls if bid == r["booking_id"]]
    assert ops == ["authorize"]
    r2 = Orchestrator(store, clock, svc).book_stay(req, approved_by="duty.manager")
    assert r2["status"] == "confirmed"
