"""Zero-setup data access for the capstone.

    from seed import get_store
    store = get_store(1)
    rooms = store.where('rooms', location='Miami, FL')

Every call to get_store() returns a fresh, independent copy of the dataset,
so tests never leak state into each other.
"""
from __future__ import annotations
import copy, json
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data" / "capstone1_reservation_dataset.json"
KEYS = {"flights": "flight_id", "rooms": "room_id", "guests": "guest_id", "bookings": "booking_id"}

class Store:
    def __init__(self, raw: dict):
        self._raw = copy.deepcopy(raw)

    @property
    def pricing_rules(self) -> dict:
        return self._raw["pricing_rules"]

    def all(self, collection: str) -> list[dict]:
        return self._raw[collection]

    def where(self, collection: str, **filters) -> list[dict]:
        """Equality filters, e.g. where('rooms', location='Miami, FL', room_type='King')."""
        return [r for r in self._raw[collection] if all(r.get(k) == v for k, v in filters.items())]

    def get(self, collection: str, key: str) -> dict | None:
        k = KEYS[collection]
        return next((r for r in self._raw[collection] if r[k] == key), None)

    def insert(self, collection: str, record: dict) -> dict:
        k = KEYS[collection]
        if self.get(collection, record[k]):
            raise ValueError(f"duplicate {k} {record[k]}")
        self._raw[collection].append(record)
        return record

    def update(self, collection: str, key: str, **changes) -> dict:
        rec = self.get(collection, key)
        if rec is None:
            raise KeyError(f"{collection}/{key} not found")
        rec.update(changes)
        return rec

    def next_id(self, collection: str, prefix: str) -> str:
        n = len(self._raw[collection]) + 1
        while self.get(collection, f"{prefix}{n:04d}"):
            n += 1
        return f"{prefix}{n:04d}"

def get_store(project: int = 1) -> Store:
    if project != 1:
        raise ValueError("this repo ships the dataset for capstone project 1 only")
    return Store(json.loads(DATA.read_text(encoding="utf-8")))
