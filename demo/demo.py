"""In-session demo driver (instructor).  python demo/demo.py 1 .. 5 | all

Scenes 3-5 need an implementation in src/reservation (learners build it; instructors copy the
reference solution from the answer key into a demo branch).
"""
import json, subprocess, sys
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
sys.stdout.reconfigure(line_buffering=True)
from seed import get_store
from conftest import FakeClock

def h(t): print(f"\n=== {t} ===")

def s1():
    h("1 Zero-setup data")
    s = get_store(1)
    print("  counts:", {k: len(s.all(k)) for k in ("flights", "rooms", "guests", "bookings")})
    print("  Miami rooms:", [r["room_id"] for r in s.where("rooms", location="Miami, FL")])
    r = s.pricing_rules
    print("  pricing order:", r["order"], "| hold_minutes:", r["hold_minutes"])

def s2():
    h("2 Guardrails in the repo")
    for p in [".cursor/rules/constitution.mdc", ".cursor/agents/pricing-agent.md", ".cursor/agents/booking-agent.md",
              ".cursor/agents/payment-agent.md", ".cursor/mcp.json", ".cursor/hooks.json", ".cursorignore", ".cursor/BUGBOT.md"]:
        print(f"  {'OK ' if (ROOT / p).exists() else 'MISSING'} {p}")
    for ev in [{"tool_name": "refund", "tool_input": {"booking_id": "B-0005"}}, {"tool_name": "authorize", "tool_input": {"booking_id": "B-0005"}}]:
        out = subprocess.run([sys.executable, "hooks/approval_gate.py"], cwd=ROOT, input=json.dumps(ev), capture_output=True, text=True).stdout
        print(f"  hook {ev['tool_name']:<9} -> {json.loads(out)['permission']}")
    subprocess.run([sys.executable, "-m", "tools.mcp_smoke"], cwd=ROOT, stderr=subprocess.DEVNULL)

def _impl():
    try:
        from reservation.booking import BookingService  # noqa
        return True
    except ImportError:
        print("  src/reservation not implemented yet (expected on the starter branch).")
        return False

def s3():
    h("3 Acceptance checks AC-1..AC-6 + governance")
    subprocess.run([sys.executable, "-m", "pytest", "checks", "-q"], cwd=ROOT)

def s4():
    h("4 Orchestrator -> pricing / booking / payment subagents, with the human gate")
    if not _impl(): return
    from reservation.booking import BookingService
    from reservation.orchestrator import Orchestrator
    from reservation.models import StayRequest
    from reservation.payment import MockPaymentGateway
    store, clock = get_store(1), FakeClock(); svc = BookingService(store, clock, MockPaymentGateway())
    req = StayRequest(location="London, UK", check_in=date(2027, 1, 10), check_out=date(2027, 1, 13), guests=2, guest_id="G-005")
    r = Orchestrator(store, clock, svc).book_stay(req)
    for t in r["trace"]: print("  " + t)
    print(f"  -> {r['status']}  ({r['booking_id']}, total {r['quote']['total']} {r['quote']['currency']})")
    c = svc.confirm(r["booking_id"], approved_by="duty.manager")
    print(f"  human approves -> {c.status} payment {c.payment_ref}")
    x1 = svc.cancel(c.booking_id, approved_by="duty.manager"); x2 = svc.cancel(c.booking_id, approved_by="duty.manager")
    print(f"  cancel twice -> {x1.status}, refund {x1.refund_id} / {x2.refund_id}; refund calls = "
          f"{[op for op, b in svc.payment.calls if b == c.booking_id].count('refund')}")
    print("  audit:", [(e['from'], e['to'], e['actor']) for e in svc.audit.entries if e['booking_id'] == c.booking_id])

def s5():
    h("5 Hold expiry (AC-5) and double-booking (AC-4)")
    if not _impl(): return
    from reservation.booking import BookingService
    from reservation.payment import MockPaymentGateway
    from reservation.errors import NotAvailable
    store, clock = get_store(1), FakeClock(); svc = BookingService(store, clock, MockPaymentGateway())
    b = svc.hold("room", "R-NYC-103", "G-002", date(2027, 1, 5), date(2027, 1, 7))
    print(f"  hold {b.booking_id} {b.status} expires {b.expires_at:%H:%M:%S}")
    try:
        svc.hold("room", "R-NYC-103", "G-006", date(2027, 1, 6), date(2027, 1, 8))
    except NotAvailable as e:
        print(f"  second hold -> NotAvailable: {e}")
    clock.advance(minutes=15, seconds=1)
    print(f"  +15m01s scheduler -> cancelled {svc.expire_holds()}; room free again: "
          f"{svc.hold('room', 'R-NYC-103', 'G-006', date(2027, 1, 6), date(2027, 1, 8)).status}")

S = {"1": s1, "2": s2, "3": s3, "4": s4, "5": s5}
if __name__ == "__main__":
    keys = sys.argv[1:] or ["all"]
    for k in (S if keys[0] == "all" else keys): S[k]()
