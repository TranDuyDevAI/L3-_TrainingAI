"""Persist a compact XRayAI plan and resume from a separate process."""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from A01.loop import GOAL, LIMITS, DATA, run

PLAN = dict(goal=GOAL, steps={"summary":"Read baseline and stop status",
                              "trials":"Read trial APs", "finish":"Verify both sources"},
            limits=LIMITS, source="A01/snapshot.json")


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf8")
    tmp.replace(path)


def progress(s):
    return {step: ("done" if step in s["facts"] or
                   (step == "finish" and s.get("status") == "done") else "pending")
            for step in PLAN["steps"]}


def restore(record):
    s = record["state"]
    if (record["plan"] != PLAN or record["source"] != DATA or s["goal"] != GOAL
            or record["progress"] != progress(s) or s.get("status") != "paused"
            or s["limits"] != LIMITS or not 0 <= s["elapsed"] <= LIMITS["seconds"]):
        raise ValueError("Checkpoint incompatible with plan, dataset or budget")
    facts = {}
    tokens = 0
    for i, e in enumerate(s["events"], 1):
        if e["turn"] != i or any(type(n) is not int or n < 0 for n in e["usage"]):
            raise ValueError("Invalid history")
        tokens += sum(e["usage"])
        if "tool_result" in e:
            key = e["action"]
            if key not in DATA or e["tool_result"] != DATA[key] or key in facts:
                raise ValueError("Invalid observation")
            facts[key] = DATA[key]
    if not facts or (facts, tokens, len(s["events"])) != (s["facts"], s["tokens"], s["turns"]):
        raise ValueError("Counters or evidence mismatch")
    return s


def execute(mode, directory=HERE, runner=run):
    plan = directory / "plan.json"
    path = directory / "checkpoint.json"
    pid = os.getpid()
    if mode == "start":
        save(plan, PLAN)
        state = None
        previous = None
    elif mode == "resume":
        if json.loads(plan.read_text()) != PLAN:
            raise ValueError("Plan changed")
        record = json.loads(path.read_text())
        if record["state"].get("status") == "done":
            raise ValueError("Already finished. Use start for a fresh demo.")
        state = restore(record)
        previous = dict(pid=record["pid"], turns=state["turns"], tokens=state["tokens"],
                        elapsed=state["elapsed"], completed=list(state["facts"]))
        for key in ("reason", "status", "limits"):
            state.pop(key)
    else:
        raise ValueError("Use start or resume")

    def persist(s):
        paused = dict(s, status="paused", reason="checkpoint", limits=LIMITS)
        save(path, dict(pid=pid, plan=PLAN, source=DATA, progress=progress(paused), state=paused))
        return mode == "start"

    result = runner(state=state, checkpoint=persist)
    log = dict(pid=pid, resumed_from=previous, progress=progress(result), state=result)
    save(directory / (mode + ".json"), log)
    print(mode, pid, previous, result["reason"], result["turns"], result["tokens"])
    if result["reason"] != ("checkpoint" if mode == "start" else "verified"):
        raise RuntimeError(result["reason"])
    if mode == "start":
        save(directory / "first_checkpoint.json", json.loads(path.read_text()))
    else:
        save(path, dict(pid=pid, plan=PLAN, source=DATA, progress=progress(result), state=result))
    return log


if __name__ == "__main__":
    execute(sys.argv[1])
