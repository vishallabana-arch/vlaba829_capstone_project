"""Check the mock Payment MCP server starts and its tools work over stdio.  python -m tools.mcp_smoke"""
import asyncio, json, sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
ROOT = Path(__file__).resolve().parents[1]

def j(res):
    if res.isError:
        raise SystemExit(res.content[0].text)
    return res.structuredContent or json.loads(res.content[0].text)

async def main():
    p = StdioServerParameters(command=sys.executable, args=[str(ROOT / "mcp_payment" / "server.py")])
    async with stdio_client(p) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            print("  tools:", [t.name for t in (await s.list_tools()).tools])
            a = j(await s.call_tool("authorize", {"booking_id": "B-0099", "amount": 712.4, "currency": "USD",
                                                  "idempotency_key": "B-0099:authorize"}))
            c = j(await s.call_tool("capture", {"auth_ref": a["auth_ref"], "booking_id": "B-0099",
                                                "idempotency_key": "B-0099:capture"}))
            f1 = j(await s.call_tool("refund", {"payment_ref": c["payment_ref"], "booking_id": "B-0099", "amount": 712.4,
                                                "idempotency_key": "B-0099:refund"}))
            f2 = j(await s.call_tool("refund", {"payment_ref": c["payment_ref"], "booking_id": "B-0099", "amount": 712.4,
                                                "idempotency_key": "B-0099:refund"}))
            print(f"  authorize {a['status']} · capture {c['status']} · refund {f1['refund_id']} · replay {f2['refund_id']} replayed={f2['replayed']}")

asyncio.run(main())
