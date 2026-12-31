"""Measure A01 without recording prompts, tool payloads or exception text."""
import json
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from A01 import loop

# Expected host stop and number of tool reads actually completed.
CASES = {
    "short_generation": ("max_tokens", 0),
    "normal": ("verified", 2),
    "one_turn": ("max_turns", 1),
    "unknown_tool": ("invalid_output", 0),
    "bad_args": ("invalid_arguments", 0),
    "timeout": ("deadline", 0),
    "repeat_read": ("repeat", 2),
    "no_usage": ("missing_usage", 0),
}
LIVE = {"normal", "one_turn", "short_generation"}
TAXONOMY = {
    "verified": "success", "max_tokens": "generation_truncated",
    "max_turns": "turn_budget", "invalid_output": "schema",
    "invalid_arguments": "arguments", "deadline": "timeout",
    "repeat": "loop", "missing_usage": "accounting",
}


def fixture(case):
    if case == "timeout":
        raise TimeoutError()
    if case == "no_usage":
        return {"done_reason": "stop"}
    action = "delete" if case == "unknown_tool" else "summary"
    answer = "plateau" if case == "bad_args" else "pending"
    return dict(done_reason="stop", prompt_eval_count=1, eval_count=1,
                response=json.dumps(dict(action=action, answer=answer)))


def observe(case):
    expected, reads = CASES[case]
    trace_id = uuid.uuid4().hex
    started = datetime.now(timezone.utc).isoformat()
    timings = []

    def measured(*args):
        start = time.perf_counter()
        try:
            if case == "short_generation":
                text, cap, timeout, available = args
                return loop.bounded_call(text, min(cap, 1), timeout, available)
            return loop.bounded_call(*args) if case in LIVE else fixture(case)
        finally:
            timings.append(round((time.perf_counter() - start) * 1000, 4))

    limits = {"turns": 1} if case == "one_turn" else {}
    state = loop.run(call=measured, limits=limits)
    turns = []
    for event, latency in zip(state["events"], timings, strict=True):
        inp, out = event.get("usage", (None, None))
        executed = "tool_result" in event
        reason = "tool_use" if executed else state["reason"]
        if event.get("action") == "finish":
            reason = "end_turn"
        turns.append(dict(turn=event["turn"], action=event.get("action"),
                          tool=event["action"] if executed else None,
                          input_tokens=inp, output_tokens=out, call_ms=latency,
                          provider_stop=event.get("provider_stop"), stop_reason=reason))
    passed = (state["reason"] == expected
              and sum(t["tool"] is not None for t in turns) == reads
              and state["status"] == ("done" if expected == "verified" else "partial"))
    return dict(trace_id=trace_id, started_utc=started, case=case,
                source="ollama" if case in LIVE else "fixture",
                model=loop.MODEL if case in LIVE else None,
                turns=turns, total_ms=round(state["elapsed"] * 1000, 4),
                tokens=state["tokens"] if all(t["input_tokens"] is not None for t in turns) else None,
                status=state["status"], stop_reason=state["reason"],
                category=TAXONOMY.get(state["reason"], "unclassified"),
                limits=dict(limits, num_predict=1 if case == "short_generation" else 96),
                expected=expected, passed=passed)


if __name__ == "__main__":
    rows = []
    for name in CASES:
        row = observe(name)
        rows.append(row)
        print(name, row["stop_reason"], row["tokens"], row["total_ms"], row["passed"])
    (HERE / "traces.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf8")
    sys.exit(0 if all(r["passed"] for r in rows) else 1)
