# Cursor prompts by build step (starting points — adapt to your model, review every diff)

1 Rules     Read .cursor/rules/constitution.mdc and docs/INTERFACE.md. Summarise the rules you will follow in 8 bullets.
2 Specify   /speckit.specify  Reservation & booking orchestration: guests search rooms and flights, get a dynamic
            price (season, occupancy surge, length-of-stay and tier discounts, in that order), and book through
            hold (15 min) -> pay -> confirm -> cancel with refund. Include AC-1..AC-6 from the build guide as
            Given/When/Then. Out of scope: real payments, loyalty points, UI.
   Clarify  /speckit.clarify   (expect: rounding, inclusive dates, what blocks inventory, approval roles)
3 Plan      [Plan Mode, Shift+Tab] Propose a topology: orchestrator + pricing-agent, booking-agent, payment-agent
            (see .cursor/agents). Fast model for CRUD/search, reasoning model for pricing. Map each AC to a module
            and a test file. Then /speckit.plan with: Python 3.11, FastAPI, Pydantic v2, pytest, in-memory store
            via seed.get_store(), signatures from docs/INTERFACE.md.
4 Tasks     /speckit.tasks   then   /speckit.analyze
5 Search    @data/capstone1_reservation_dataset.json @docs/INTERFACE.md  Implement search_rooms and search_flights
            test-first for AC-1. Show me the failing tests before any code.
  Pricing   Use the pricing-agent subagent to implement price_stay for AC-2, test-first.
6 MCP       Check .cursor/mcp.json registers marriott-payment-mock; list its tools; explain which ones the hook gates.
7 TDD       Use the booking-agent subagent: failing tests for double-booking (AC-4), hold expiry at 15 min (AC-5)
            and refund-once on cancel (AC-6); then implement until green. Run python -m pytest -q.
8 Govern    Review this diff against .cursor/BUGBOT.md. List any audit, approval, idempotency or PII gaps.
