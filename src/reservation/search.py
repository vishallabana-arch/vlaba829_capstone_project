"""Room and flight search (AC-1)."""
from __future__ import annotations

from reservation.availability import as_date, item_blocked, stay_nights


def search_rooms(store, location, check_in, check_out, guests, now):
    stay_nights(check_in, check_out)
    matches = []
    for room in store.where("rooms", location=location):
        if room.get("max_occupancy", 0) < guests:
            continue
        if item_blocked(store, "room", room["room_id"], check_in, check_out, now):
            continue
        matches.append(room)
    return matches


def search_flights(store, origin, destination, on, seats, now):
    wanted = as_date(on)
    matches = []
    for flight in store.all("flights"):
        if flight.get("origin") != origin:
            continue
        if flight.get("destination") != destination:
            continue
        if as_date(flight.get("depart_at")) != wanted:
            continue
        if flight.get("seats_available", 0) < seats:
            continue
        matches.append(flight)
    return matches
