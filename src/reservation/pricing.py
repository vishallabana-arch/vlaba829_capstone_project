"""Dynamic stay pricing (AC-2)."""
from __future__ import annotations

from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from reservation.availability import blocking_at_location, stay_nights
from reservation.errors import NotFound
from reservation.models import BreakdownStep, Quote


def _mmdd(night: date) -> tuple[int, int]:
    return (night.month, night.day)


def _parse_mmdd(text: str) -> tuple[int, int]:
    month, day = text.split("-")
    return (int(month), int(day))


def _night_in_season(night: date, start: str, end: str) -> bool:
    """Inclusive MM-DD range; start > end wraps the year (holiday_peak)."""
    n = _mmdd(night)
    lo = _parse_mmdd(start)
    hi = _parse_mmdd(end)
    if lo <= hi:
        return lo <= n <= hi
    return n >= lo or n <= hi


def _season_multiplier(rules: dict, night: date) -> Decimal:
    for season in rules.get("seasons", []):
        if _night_in_season(night, season["from"], season["to"]):
            return Decimal(str(season["multiplier"]))
    return Decimal(str(rules.get("default_season_multiplier", 1.0)))


def _surge_multiplier(rules: dict, occupancy: float) -> Decimal:
    chosen_min: float | None = None
    chosen = Decimal("1")
    for band in rules.get("occupancy_surge", []):
        minimum = float(band["min_occupancy"])
        if occupancy >= minimum and (chosen_min is None or minimum >= chosen_min):
            chosen_min = minimum
            chosen = Decimal(str(band["multiplier"]))
    return chosen


def _los_discount(rules: dict, n_nights: int) -> Decimal:
    best = Decimal("0")
    for band in rules.get("los_discounts", []):
        if n_nights >= int(band["min_nights"]):
            discount = Decimal(str(band["discount"]))
            if discount > best:
                best = discount
    return best


def _tier_discount(rules: dict, tier: str) -> Decimal:
    discounts = rules.get("tier_discounts") or {}
    return Decimal(str(discounts.get(tier, 0.0)))


def _round_stay(amount: Decimal) -> float:
    return float(amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _uniform(values: list[Decimal]) -> Decimal:
    if values and all(v == values[0] for v in values):
        return values[0]
    return Decimal("1")


def price_stay(store, room_id, check_in, check_out, tier, now) -> Quote:
    room = store.get("rooms", room_id)
    if room is None:
        raise NotFound(room_id)

    rules = store.pricing_rules
    nights = stay_nights(check_in, check_out)
    location = room["location"]
    n_rooms = len(store.where("rooms", location=location))
    base = Decimal(str(room["base_rate"]))

    season_mults: list[Decimal] = []
    surge_mults: list[Decimal] = []
    nightly_sum = Decimal("0")
    for night in nights:
        season_m = _season_multiplier(rules, night)
        occupancy = (blocking_at_location(store, location, night, now) / n_rooms) if n_rooms else 0.0
        surge_m = _surge_multiplier(rules, occupancy)
        nightly_sum += base * season_m * surge_m
        season_mults.append(season_m)
        surge_mults.append(surge_m)

    los = _los_discount(rules, len(nights))
    tier_d = _tier_discount(rules, tier)
    total = _round_stay(nightly_sum * (Decimal("1") - los) * (Decimal("1") - tier_d))

    multipliers = {
        "season": float(_uniform(season_mults)),
        "occupancy_surge": float(_uniform(surge_mults)),
        "los_discount": float(Decimal("1") - los),
        "tier_discount": float(Decimal("1") - tier_d),
    }
    order = rules.get("order") or ["season", "occupancy_surge", "los_discount", "tier_discount"]
    breakdown = [BreakdownStep(step=step, multiplier=multipliers[step]) for step in order]

    return Quote(
        total=total,
        currency=rules.get("currency", "USD"),
        breakdown=breakdown,
        room_id=room_id,
    )
