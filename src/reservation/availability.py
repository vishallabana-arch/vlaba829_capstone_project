"""Shared stay nights, overlap, and blocking rules for search, hold, and surge."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone


def as_date(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def as_dt(value) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    text = str(value).replace("Z", "+00:00")
    parsed = datetime.fromisoformat(text)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def stay_nights(check_in: date, check_out: date) -> list[date]:
    check_in, check_out = as_date(check_in), as_date(check_out)
    if check_out <= check_in:
        raise ValueError("check_in must be strictly before check_out")
    days = (check_out - check_in).days
    return [check_in + timedelta(days=i) for i in range(days)]


def ranges_overlap(a_in, a_out, b_in, b_out) -> bool:
    """Half-open [in, out) overlap."""
    return as_date(a_in) < as_date(b_out) and as_date(b_in) < as_date(a_out)


def occupies_night(booking: dict, night: date) -> bool:
    return as_date(booking["check_in"]) <= night < as_date(booking["check_out"])


def is_expired_hold(booking: dict, now: datetime) -> bool:
    if booking.get("status") != "PENDING":
        return False
    expires = as_dt(booking.get("expires_at"))
    if expires is None:
        return False
    return now >= expires


def is_blocking(booking: dict, now: datetime) -> bool:
    status = booking.get("status")
    if status == "CONFIRMED":
        return True
    if status == "PENDING" and not is_expired_hold(booking, now):
        return True
    return False


def item_blocked(store, item_type: str, item_id: str, check_in, check_out, now: datetime) -> bool:
    for booking in store.all("bookings"):
        if booking.get("item_type") != item_type or booking.get("item_id") != item_id:
            continue
        if not is_blocking(booking, now):
            continue
        if ranges_overlap(check_in, check_out, booking["check_in"], booking["check_out"]):
            return True
    return False


def blocking_at_location(store, location: str, night: date, now: datetime) -> int:
    n = 0
    rooms_here = {r["room_id"] for r in store.where("rooms", location=location)}
    for booking in store.all("bookings"):
        if booking.get("item_type") != "room" or booking.get("item_id") not in rooms_here:
            continue
        if not is_blocking(booking, now):
            continue
        if occupies_night(booking, night):
            n += 1
    return n
