"""Shared nights, overlap, and blocking (T005). Seed B-0001 / B-0002 / B-0004."""
from datetime import date, timedelta

from reservation.availability import (
    blocking_at_location,
    is_expired_hold,
    item_blocked,
    stay_nights,
)

D = date


def test_stay_nights_are_half_open():
    nights = stay_nights(D(2026, 12, 21), D(2026, 12, 24))
    assert nights == [D(2026, 12, 21), D(2026, 12, 22), D(2026, 12, 23)]


def test_stay_nights_rejects_zero_or_inverted():
    import pytest

    with pytest.raises(ValueError):
        stay_nights(D(2026, 12, 24), D(2026, 12, 24))
    with pytest.raises(ValueError):
        stay_nights(D(2026, 12, 25), D(2026, 12, 24))


def test_hold_expired_iff_now_ge_expires_at(clock):
    rec = {"status": "PENDING", "expires_at": clock.now() + timedelta(minutes=15)}
    clock.advance(minutes=14, seconds=59)
    assert is_expired_hold(rec, clock.now()) is False
    clock.advance(seconds=1)
    assert clock.now() == rec["expires_at"]
    assert is_expired_hold(rec, clock.now()) is True


def test_seed_statuses_that_block(store, clock):
    now = clock.now()
    assert item_blocked(store, "room", "R-MIA-101", D(2026, 12, 22), D(2026, 12, 23), now)
    assert not item_blocked(store, "room", "R-MIA-102", D(2026, 12, 20), D(2026, 12, 22), now)
    assert not item_blocked(store, "room", "R-MIA-103", D(2026, 12, 20), D(2026, 12, 24), now)


def test_blocking_at_location_counts_active_only(store, clock):
    now = clock.now()
    assert blocking_at_location(store, "Miami, FL", D(2026, 12, 21), now) == 1
    assert blocking_at_location(store, "Miami, FL", D(2026, 12, 23), now) == 0
