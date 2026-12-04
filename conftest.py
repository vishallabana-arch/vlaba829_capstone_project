"""Shared pytest fixtures (repo root, so tests/ and checks/ both see them)."""
from __future__ import annotations
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from seed import get_store

class FakeClock:
    """Deterministic clock. Default: 2026-12-01 09:00 UTC."""
    def __init__(self, start=datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)):
        self.t = start
    def now(self) -> datetime:
        return self.t
    def advance(self, minutes: float = 0, seconds: float = 0):
        self.t += timedelta(minutes=minutes, seconds=seconds)

@pytest.fixture
def store():
    return get_store(1)

@pytest.fixture
def clock():
    return FakeClock()
