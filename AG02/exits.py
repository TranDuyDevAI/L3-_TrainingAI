"""Operator-facing entry point for A01. Offline scenarios use scripted replies."""
import argparse
import json
from pathlib import Path
from A01 import loop

HERE = Path(__file__).resolve().parent


def investigate(call=loop.bounded_call, limits=None):
    state = loop.run(call=call, limits=limits)
    reason = state["reason"]
    result = dict(reason=reason, turns=state["turns"], tokens=state["tokens"],
                  limits=state["limits"], actions=[e.get("action") for e in state["events"]])
    if state["status"] == "done" and reason == "verified":
        return dict(result, status="done", result=state["result"])
    return dict(result, status="awaiting_human", handoff=dict(
        owner="XRayAI operator", evidence=state["facts"],
        missing=sorted(set(loop.DATA) - state["facts"].keys()),
        source="A01/snapshot.json",
        next_step="Review stop reason and snapshot manually. Decide whether to close or start a new run."))


def scripted(actions, stop="stop"):
    sequence = iter(actions)

    def reply(*args):
        action = next(sequence)
        answer = "plateau" if action == "finish" else "pending"
        return dict(done_reason=stop, prompt_eval_count=15, eval_count=5,
                    response=json.dumps(dict(action=action, answer=answer)))
    return reply


def demo():
    return dict(
        natural=investigate(scripted(["summary", "trials", "finish"])),
        steps=investigate(scripted(["summary"]), {"turns": 1}),
        tokens=investigate(scripted([]), {"tokens": 32}),
        clock=investigate(scripted([]), {"seconds": 0}),
        no_progress=investigate(scripted(["summary"] * 3)),
        oscillation=investigate(scripted(["summary", "trials", "summary"])),
        refusal=investigate(scripted(["summary"], "refusal")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    if parser.parse_args().live:
        result = investigate()
        print(json.dumps(result, indent=2))
        raise SystemExit(0 if result["status"] == "done" else 2)
    (HERE / "fixtures.json").write_text(json.dumps(demo(), indent=2) + "\n")
