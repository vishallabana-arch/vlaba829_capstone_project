"""AC-2: ordered dynamic pricing. Failing tests first."""
from datetime import date

import pytest
from reservation.payment import MockPaymentGateway

D = date


@pytest.fixture
def svc(store, clock):
    from reservation.booking import BookingService

    return BookingService(store, clock, MockPaymentGateway())


def test_ac2_pricing_order_and_total(store, clock):
    from reservation.pricing import price_stay

    q = price_stay(store, "R-MIA-104", D(2026, 12, 21), D(2026, 12, 24), "Platinum", clock.now())
    assert [s.step for s in q.breakdown] == ["season", "occupancy_surge", "los_discount", "tier_discount"]
    assert q.total == pytest.approx(712.40, abs=0.005)


def test_ac2_occupancy_surge_applies(store, clock, svc):
    from reservation.pricing import price_stay

    for r in ("R-MIA-102", "R-MIA-103"):
        svc.hold("room", r, "G-001", D(2026, 12, 21), D(2026, 12, 24))
    q = price_stay(store, "R-MIA-104", D(2026, 12, 21), D(2026, 12, 24), "Platinum", clock.now())
    assert q.total == pytest.approx(759.89, abs=0.005)


def test_ac2_off_season_member_no_discounts(store, clock):
    from reservation.pricing import price_stay

    q = price_stay(store, "R-NYC-101", D(2027, 2, 10), D(2027, 2, 12), "Member", clock.now())
    assert q.total == pytest.approx(558.00, abs=0.005)
