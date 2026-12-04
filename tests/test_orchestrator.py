"""Orchestrator book_stay end-to-end. Failing tests first."""
from datetime import date

import pytest
from reservation.payment import MockPaymentGateway

D = date


def test_orchestrator_end_to_end(store, clock):
    from reservation.booking import BookingService
    from reservation.models import StayRequest
    from reservation.orchestrator import Orchestrator

    svc = BookingService(store, clock, MockPaymentGateway())
    req = StayRequest(
        location="London, UK",
        check_in=D(2027, 1, 10),
        check_out=D(2027, 1, 13),
        guests=2,
        guest_id="G-005",
    )
    o = Orchestrator(store, clock, svc)
    r = o.book_stay(req)
    assert r["status"] == "awaiting_approval"
    ops = [op for op, bid in svc.payment.calls if bid == r["booking_id"]]
    assert ops == ["authorize"]
    assert r["quote"]["total"] == pytest.approx(602.78, abs=0.005)
    r2 = Orchestrator(store, clock, svc).book_stay(req, approved_by="duty.manager")
    assert r2["status"] == "confirmed"


def test_orchestrator_no_availability(store, clock):
    from reservation.booking import BookingService
    from reservation.models import StayRequest
    from reservation.orchestrator import Orchestrator

    svc = BookingService(store, clock, MockPaymentGateway())
    req = StayRequest(
        location="Atlantis, OC",
        check_in=D(2027, 1, 10),
        check_out=D(2027, 1, 13),
        guests=2,
        guest_id="G-005",
    )
    r = Orchestrator(store, clock, svc).book_stay(req)
    assert r["status"] == "no_availability"


def test_orchestrator_confirmed_captures(store, clock):
    from reservation.booking import BookingService
    from reservation.models import StayRequest
    from reservation.orchestrator import Orchestrator

    svc = BookingService(store, clock, MockPaymentGateway())
    req = StayRequest(
        location="London, UK",
        check_in=D(2027, 1, 10),
        check_out=D(2027, 1, 13),
        guests=2,
        guest_id="G-005",
    )
    r = Orchestrator(store, clock, svc).book_stay(req, approved_by="duty.manager")
    assert r["status"] == "confirmed"
    assert [op for op, bid in svc.payment.calls if bid == r["booking_id"]] == [
        "authorize",
        "capture",
    ]


def test_orchestrator_cheapest_is_r_lon_103(store, clock):
    from reservation.booking import BookingService
    from reservation.models import StayRequest
    from reservation.orchestrator import Orchestrator

    svc = BookingService(store, clock, MockPaymentGateway())
    req = StayRequest(
        location="London, UK",
        check_in=D(2027, 1, 10),
        check_out=D(2027, 1, 13),
        guests=2,
        guest_id="G-005",
    )
    r = Orchestrator(store, clock, svc).book_stay(req)
    assert r["quote"]["room_id"] == "R-LON-103"
    assert r["quote"]["total"] == pytest.approx(602.78, abs=0.005)
