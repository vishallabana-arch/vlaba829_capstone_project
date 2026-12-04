"""Public models: StayRequest, Quote, Booking."""
from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class StayRequest(BaseModel):
    location: str
    check_in: date
    check_out: date
    guests: int
    guest_id: str


class BreakdownStep(BaseModel):
    step: str
    multiplier: float = 1.0
    detail: str = ""


class Quote(BaseModel):
    total: float
    currency: str = "USD"
    breakdown: list[BreakdownStep] = Field(default_factory=list)
    room_id: Optional[str] = None


class Booking(BaseModel):
    model_config = ConfigDict(extra="allow")

    booking_id: str
    status: str
    expires_at: Optional[datetime] = None
    total: float = 0.0
    refund_id: Optional[str] = None
    payment_ref: Optional[str] = None
    auth_ref: Optional[str] = None
    item_type: Optional[str] = None
    item_id: Optional[str] = None
    guest_id: Optional[str] = None
