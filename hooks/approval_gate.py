#!/usr/bin/env python3
"""Cursor beforeMCPExecution hook: human approval gate for payment capture and refund.

Denies capture/refund unless the booking_id is listed in approvals/approved.json with an approver.
Allows everything else. Appends a line to metrics/mcp_audit.log (ids only, no PII).
"""
import json, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATED = {"capture", "refund"}

def decide(event: dict) -> dict:
    tool = event.get("tool_name", "")
    args = event.get("tool_input") or {}
    if isinstance(args, str):
        try: args = json.loads(args)
        except json.JSONDecodeError: args = {}
    if tool not in GATED:
        return {"permission": "allow"}
    try:
        approved = json.loads((ROOT / "approvals" / "approved.json").read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        approved = {}
    entry = approved.get(str(args.get("booking_id", "")))
    if entry and entry.get("approved_by") and tool in entry.get("operations", []):
        return {"permission": "allow"}
    msg = f"{tool} for {args.get('booking_id')} needs human approval in approvals/approved.json"
    return {"permission": "deny", "user_message": msg, "agent_message": msg + ". Ask the user; do not retry."}

def main():
    ev = json.loads(sys.stdin.read() or "{}")
    out = decide(ev)
    log = ROOT / "metrics" / "mcp_audit.log"; log.parent.mkdir(exist_ok=True)
    with log.open("a") as f:
        f.write(json.dumps({"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                            "tool": ev.get("tool_name"), "decision": out["permission"]}) + "\n")
    print(json.dumps(out))

if __name__ == "__main__":
    main()
