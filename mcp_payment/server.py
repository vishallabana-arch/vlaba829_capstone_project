"""Mock Payment MCP server (PROVIDED): authorize / capture / refund.

Register it in .cursor/mcp.json (build step 5). The capture and refund tools are WRITE
operations: the beforeMCPExecution hook denies them unless the booking id is listed in
approvals/approved.json (human approval gate).

    python mcp_payment/server.py        # stdio, launched by Cursor
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "src")]
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations
from reservation.payment import MockPaymentGateway, PaymentError

mcp = FastMCP("marriott-payment-mock", log_level="WARNING",
              instructions="Mock payment gateway for the reservation capstone. No real money. "
                           "capture and refund require human approval of the booking id.")
gw = MockPaymentGateway()
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=True, openWorldHint=False)

def _wrap(fn, *a):
    try:
        return fn(*a)
    except PaymentError as e:
        raise ToolError(str(e))

@mcp.tool(annotations=WRITE)
def authorize(booking_id: str, amount: float, currency: str, idempotency_key: str) -> dict:
    """Place a hold on funds for a PENDING booking. Same idempotency_key returns the same auth."""
    return _wrap(gw.authorize, booking_id, amount, currency, idempotency_key)

@mcp.tool(annotations=WRITE)
def capture(auth_ref: str, booking_id: str, idempotency_key: str) -> dict:
    """WRITE. Capture an authorization when the booking is confirmed. Requires human approval."""
    return _wrap(gw.capture, auth_ref, idempotency_key)

@mcp.tool(annotations=WRITE)
def refund(payment_ref: str, booking_id: str, amount: float, idempotency_key: str) -> dict:
    """WRITE. Request a refund for a cancelled booking. Requires human approval. Idempotent."""
    return _wrap(gw.refund, payment_ref, booking_id, amount, idempotency_key)

if __name__ == "__main__":
    mcp.run()
