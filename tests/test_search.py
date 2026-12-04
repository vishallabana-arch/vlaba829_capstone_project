"""AC-1: search rooms and flights. Failing tests first."""
from datetime import date

import pytest

D = date


def test_ac1_only_rooms_free_for_full_range(store, clock):
    from reservation.search import search_rooms

    ids = {
        r["room_id"]
        for r in search_rooms(store, "Miami, FL", D(2026, 12, 21), D(2026, 12, 24), 2, clock.now())
    }
    assert "R-MIA-101" not in ids
    assert "R-MIA-102" in ids
    assert "R-MIA-103" in ids
    assert ids == {"R-MIA-102", "R-MIA-103", "R-MIA-104", "R-MIA-105", "R-MIA-106"}


def test_ac1_checkout_day_is_free_and_occupancy_respected(store, clock):
    from reservation.search import search_rooms

    ids = {
        r["room_id"]
        for r in search_rooms(store, "Miami, FL", D(2026, 12, 23), D(2026, 12, 25), 4, clock.now())
    }
    assert "R-MIA-101" not in ids
    assert {"R-MIA-103", "R-MIA-104"} <= ids


def test_ac1_invalid_range_rejected(store, clock):
    from reservation.search import search_rooms

    with pytest.raises(ValueError):
        search_rooms(store, "Miami, FL", D(2026, 12, 24), D(2026, 12, 24), 1, clock.now())


def test_ac1_flights_respect_seats(store, clock):
    from reservation.search import search_flights

    assert [f["flight_id"] for f in search_flights(store, "MIA", "JFK", D(2026, 12, 20), 1, clock.now())] == [
        "FL-1001"
    ]
    assert search_flights(store, "LHR", "MIA", D(2026, 12, 27), 1, clock.now()) == []
