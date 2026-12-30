"""A04: read-only investigation with a separate operator-controlled export."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from A01 import loop

CONFIG = json.loads((HERE / "runtime.json").read_text(encoding="utf8"))
REPORT = HERE / "auto320_report.json"


def validate(config):
    if (config["controller"] != "A01.loop" or config["model"] != loop.MODEL
            or config["default_mode"] != "plan"
            or config["model_tools"] != {"summary": "read", "trials": "read"}
            or set(loop.DATA) != set(config["model_tools"])
            or config["host_only"] != {"export_report": "execute_with_approval_create_only"}):
        raise ValueError("Runtime or permissions mismatch")
    limits = config["limits"]
    if set(limits) != set(loop.LIMITS) or any(
            type(v) is not int or not 0 < v <= loop.LIMITS[k] for k, v in limits.items()):
        raise ValueError("Invalid budget")


def run(mode="plan", approval=None, call=loop.bounded_call):
    validate(CONFIG)
    if mode not in ("plan", "execute") or (mode == "plan" and approval is not None):
        return {"status": "denied", "reason": "invalid_mode"}
    if mode == "execute" and not approval:
        return {"status": "denied", "reason": "approval_required"}

    state = loop.run(limits=CONFIG["limits"], call=call)
    trace = dict(mode=mode, agent=state)
    if state["status"] != "done" or state["reason"] != "verified":
        return dict(trace, status="blocked", reason=state["reason"])

    plan = dict(action="export_report", target=REPORT.name, model=CONFIG["model"],
                evidence=state["facts"], result=state["result"])
    payload = (json.dumps(plan, sort_keys=True, indent=2) + "\n").encode()
    digest = hashlib.sha256(payload).hexdigest()
    trace.update(plan=plan, plan_id=digest)
    if mode == "plan":
        return dict(trace, status="planned")
    if approval != digest:
        return dict(trace, status="denied", reason="plan_mismatch")
    try:
        with REPORT.open("xb") as f:
            f.write(payload)
    except FileExistsError:
        return dict(trace, status="denied", reason="already_exists")
    except OSError:
        return dict(trace, status="error", reason="write_failed")
    return dict(trace, status="created")


if __name__ == "__main__":
    validate(CONFIG)
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", nargs="?", choices=["plan", "execute"], default=CONFIG["default_mode"])
    parser.add_argument("--approve")
    args = parser.parse_args()
    result = run(args.mode, args.approve)
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["status"] in ("planned", "created") else 1)
