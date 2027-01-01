"""Summarize local workflow traces without exposing raw log input."""
import argparse
import json
import math
from pathlib import Path
from W03.app import report, HOME


def summarize(rows):
    times = sorted(r["ms"] for r in rows if isinstance(r.get("ms"), (int, float)))
    known = [r for r in rows if isinstance(r.get("tokens"), int) and r.get("votes")
             and all(not v.get("error") and not v.get("usage_unknown") for v in r["votes"])]
    total = sum(r["tokens"] for r in known)
    return dict(runs=len(rows), by_status={s:sum(r.get("status")==s for r in rows)
                for s in ("done","review","dead_letter","disabled")},
                p95_ms=times[math.ceil(.95*len(times))-1] if times else None,
                measured_tokens=total, usage_complete_runs=len(known),
                usage_unknown_runs=len(rows)-len(known),
                avg_tokens=total/len(known) if known else None,
                currency_cost=None, cost_note="Local Ollama: token proxy, no verified electricity cost")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--home", type=Path, default=HOME)
    args = parser.parse_args()
    print(json.dumps(summarize(report(args.home)), indent=2))
