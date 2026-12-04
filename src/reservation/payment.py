"""Mock payment gateway (PROVIDED). Used directly by tests and wrapped by mcp_payment/server.py.

authorize -> capture -> refund, all idempotent on idempotency_key. No real money, no card data:
callers pass a booking id and an amount; the gateway returns opaque payment refs.
"""
from __future__ import annotations
import itertools
from dataclasses import dataclass, field

class PaymentError(Exception): ...

@dataclass
class MockPaymentGateway:
    calls: list[tuple[str, str]] = field(default_factory=list)       # (operation, booking_id) for assertions
    _by_key: dict[str, dict] = field(default_factory=dict)
    _auths: dict[str, dict] = field(default_factory=dict)
    _seq: itertools.count = field(default_factory=lambda: itertools.count(1))
    fail_next: str | None = None                                       # "authorize" | "capture" | "refund"

    def _once(self, op, key, fn):
        if key in self._by_key:
            return {**self._by_key[key], "replayed": True}
        if self.fail_next == op:
            self.fail_next = None
            raise PaymentError(f"{op} declined by gateway (simulated)")
        out = {**fn(), "replayed": False}
        self._by_key[key] = out
        return out

    def authorize(self, booking_id: str, amount: float, currency: str, idempotency_key: str) -> dict:
        def run():
            self.calls.append(("authorize", booking_id))
            ref = f"AUTH-{next(self._seq):05d}"
            self._auths[ref] = {"booking_id": booking_id, "amount": round(amount, 2), "captured": False}
            return {"auth_ref": ref, "status": "AUTHORIZED", "amount": round(amount, 2), "currency": currency}
        return self._once("authorize", idempotency_key, run)

    def capture(self, auth_ref: str, idempotency_key: str) -> dict:
        def run():
            a = self._auths.get(auth_ref)
            if not a:
                raise PaymentError(f"unknown auth_ref {auth_ref}")
            self.calls.append(("capture", a["booking_id"])); a["captured"] = True
            return {"payment_ref": f"PAY-{next(self._seq):05d}", "auth_ref": auth_ref, "status": "CAPTURED", "amount": a["amount"]}
        return self._once("capture", idempotency_key, run)

    def refund(self, payment_ref: str, booking_id: str, amount: float, idempotency_key: str) -> dict:
        def run():
            self.calls.append(("refund", booking_id))
            return {"refund_id": f"RF-{next(self._seq):05d}", "payment_ref": payment_ref, "status": "REFUND_REQUESTED", "amount": round(amount, 2)}
        return self._once("refund", idempotency_key, run)
