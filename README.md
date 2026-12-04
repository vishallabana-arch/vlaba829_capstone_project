# Reservation & Booking Orchestration — capstone 1 starter (Marriott Agentic Engineering with Cursor)

Spec a search + dynamic-pricing + hold → confirm → cancel booking service with an orchestrator and
pricing / booking / payment subagents, delivered spec-first in Cursor. All data is synthetic.

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest tests -q            # 2 passed (starter)
python -m pytest checks -q           # 16 failing until you build src/reservation (final gate)
python -m tools.mcp_smoke            # mock Payment MCP server works
python demo/demo.py 1 2              # data + guardrails tour
```

| Path | What it is |
|---|---|
| `data/capstone1_reservation_dataset.json` | 10 flights · 18 rooms · 6 guests · pricing_rules · 4 bookings |
| `data/pii/` | Guest contact details — excluded by `.cursorignore`; never needed |
| `seed.py`, `conftest.py` | `get_store(1)`, fixtures `store` and `clock` (fake clock) |
| `src/reservation/` | PROVIDED: `payment.py` (mock gateway), `clock.py`. YOU BUILD the rest |
| `mcp_payment/server.py` | Mock Payment MCP server: authorize / capture / refund |
| `.cursor/` | constitution rule, 3 subagents, `mcp.json`, `hooks.json`, `BUGBOT.md` |
| `hooks/approval_gate.py`, `approvals/` | Human approval gate for capture / refund |
| `docs/INTERFACE.md`, `docs/PROMPTS.md` | Signatures the checks import; prompts per build step |
| `checks/` | Acceptance checks AC-1..AC-6 + governance (do not edit) |
| `tools/cycle_time.py` | Manual vs Cursor-assisted timing (≥ 30% target) |
| `.github/workflows/` | pytest, gitleaks secret scan, CodeQL |
