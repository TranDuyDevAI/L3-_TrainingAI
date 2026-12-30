"""Scripted fault injection. No network or inference needed."""
import json
from pathlib import Path
from O01.controller import run
from O02.budget import Budget, Breakers

DATA = json.loads((Path(__file__).resolve().parents[1] / "A01/snapshot.json").read_bytes())


def simulate(faults, breakers=None, **cfg):
    problems = iter(faults)

    def backend(body, timeout):
        stop = "reason" in body["format"]["properties"]
        answer = {"reason": "plateau"} if stop else {"trial": 3}
        if not stop:
            fault = next(problems, None)
            if fault == "wrong":
                answer = {"trial": 1}
            elif fault:
                return dict(error=fault, retry_after="120" if fault == 429 else None)
        return dict(text=json.dumps(answer), usage=[20, 5])

    return run(DATA, budget=Budget(backend, breakers, **cfg))


def scenarios():
    shared = Breakers()
    return {
        "timeout_then_ok": simulate(["timeout"]),
        "permanent": simulate([403]),
        "retry_after_too_long": simulate([429]),
        "overloaded": simulate([529, 503], shared),
        "open_circuit": simulate([], shared),
        "partial_budget": simulate([], steps=1),
        "corrected": simulate(["wrong"]),
        "no_progress": simulate(["wrong", "wrong"]),
    }


if __name__ == "__main__":
    logs = scenarios()
    Path(__file__).with_name("failures.json").write_text(
        json.dumps(logs, indent=2) + "\n", encoding="utf8")
    for name, record in logs.items():
        print(name, record["status"], record["reason"], record["errors"])
