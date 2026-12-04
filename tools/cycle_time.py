"""Productivity proof: time one task manually vs Cursor-assisted (target >= 30% saving).

    python -m tools.cycle_time start "price_stay" --mode manual
    python -m tools.cycle_time stop  "price_stay" --mode manual
    python -m tools.cycle_time start "hold+expiry" --mode cursor
    python -m tools.cycle_time stop  "hold+expiry" --mode cursor
    python -m tools.cycle_time report
Compare comparable tasks of similar size. Times are wall-clock minutes from start to tests green.
"""
import argparse, csv, json, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV, OPEN = ROOT / "metrics" / "cycle_time.csv", ROOT / "metrics" / ".open.json"

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["start", "stop", "report"]); ap.add_argument("task", nargs="?")
    ap.add_argument("--mode", choices=["manual", "cursor"])
    a = ap.parse_args(argv); CSV.parent.mkdir(exist_ok=True)
    opened = json.loads(OPEN.read_text()) if OPEN.exists() else {}
    if a.action == "start":
        opened[f"{a.task}|{a.mode}"] = time.time(); OPEN.write_text(json.dumps(opened))
        print(f"  started {a.task} ({a.mode})")
    elif a.action == "stop":
        t0 = opened.pop(f"{a.task}|{a.mode}"); OPEN.write_text(json.dumps(opened))
        mins = round((time.time() - t0) / 60, 1); new = not CSV.exists()
        with CSV.open("a", newline="") as f:
            w = csv.writer(f)
            if new: w.writerow(["task", "mode", "minutes"])
            w.writerow([a.task, a.mode, mins])
        print(f"  {a.task} ({a.mode}): {mins} min")
    else:
        rows = list(csv.DictReader(CSV.open())) if CSV.exists() else []
        tot = {m: sum(float(r["minutes"]) for r in rows if r["mode"] == m) for m in ("manual", "cursor")}
        n = {m: sum(1 for r in rows if r["mode"] == m) for m in ("manual", "cursor")}
        if not (n["manual"] and n["cursor"]):
            print("  need at least one manual and one cursor task"); return
        avg = {m: tot[m] / n[m] for m in tot}
        delta = (avg["manual"] - avg["cursor"]) / avg["manual"]
        print(f"  manual avg {avg['manual']:.1f} min · cursor avg {avg['cursor']:.1f} min · saving {delta:.0%} "
              f"({'meets' if delta >= 0.30 else 'below'} 30% target)")

if __name__ == "__main__":
    main()
