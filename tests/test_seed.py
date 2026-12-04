"""Example test (passes on the starter). Put your TDD tests for AC-1..AC-6 next to it."""
from seed import get_store

def test_dataset_counts():
    s = get_store(1)
    assert [len(s.all(k)) for k in ("flights", "rooms", "guests", "bookings")] == [10, 18, 6, 4]

def test_store_copies_are_independent():
    a, b = get_store(1), get_store(1)
    a.update("bookings", "B-0001", status="CANCELLED")
    assert b.get("bookings", "B-0001")["status"] == "CONFIRMED"
