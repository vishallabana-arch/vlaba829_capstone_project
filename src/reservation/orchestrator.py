"""Stay booking orchestrator: search → price → hold → optional confirm."""
from __future__ import annotations

from reservation.models import StayRequest
from reservation.pricing import price_stay
from reservation.search import search_rooms


class Orchestrator:
    def __init__(self, store, clock, service):
        self.store = store
        self.clock = clock
        self.service = service

    def book_stay(self, request: StayRequest, approved_by=None) -> dict:
        now = self.clock.now()
        rooms = search_rooms(
            self.store,
            request.location,
            request.check_in,
            request.check_out,
            request.guests,
            now,
        )
        if not rooms:
            return {
                "status": "no_availability",
                "booking_id": None,
                "quote": None,
                "trace": ["0 rooms available for the stay."],
            }
        guest = self.store.get("guests", request.guest_id) or {}
        tier = guest.get("tier", "Member")
        priced = [
            (
                room,
                price_stay(
                    self.store, room["room_id"], request.check_in, request.check_out, tier, now
                ),
            )
            for room in rooms
        ]
        room, quote = min(priced, key=lambda pair: pair[1].total)
        trace = [
            f"{len(rooms)} rooms available for the stay.",
            f"{len(priced)} quotes. Cheapest is {room['room_id']} at {quote.total} {quote.currency}.",
        ]
        booking = self.service.hold(
            "room", room["room_id"], request.guest_id, request.check_in, request.check_out
        )
        expires = booking.expires_at.strftime("%H:%M") if booking.expires_at else ""
        trace.append(f"Hold {booking.booking_id}, status {booking.status}, expires at {expires}.")
        trace.append(
            f"Authorize for {quote.total} {quote.currency}. Funds are reserved, not captured."
        )
        payload = {
            "booking_id": booking.booking_id,
            "quote": {"total": quote.total, "currency": quote.currency, "room_id": room["room_id"]},
            "trace": trace,
        }
        if not approved_by:
            payload["status"] = "awaiting_approval"
            return payload
        confirmed = self.service.confirm(booking.booking_id, approved_by=approved_by)
        payload["status"] = "confirmed"
        payload["booking_id"] = confirmed.booking_id
        return payload
