# Quickstart validation

## Prerequisites

```powershell
cd C:\Users\vlaba829\Capstone\marriott-reservation-capstone
.\.venv\Scripts\activate
pip install -r requirements.txt
```

## Learner tests then acceptance gate

```powershell
python -m pytest tests -q
python -m pytest checks -q
```

Expect learner tests green, then all AC-1..AC-6 + governance checks green.

## Scene 4 (orchestrator trace)

```powershell
python demo/demo.py 4
```

Expected behaviour (not exact log wording): London 10–13 Jan 2027, G-005, six rooms quoted, cheapest **R-LON-103 / 602.78 USD**, hold PENDING expires 09:15, authorize only, then confirm with `duty.manager`, cancel twice one refund, audit None→PENDING→CONFIRMED→CANCELLED.

## Guardrails

- Do not edit `checks/`
- Do not read `data/pii/`
- Use `booking_id` / `guest_id` only in output
