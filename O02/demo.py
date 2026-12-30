"""Real local Ollama requests with controlled failures on the ranker."""
import json
from pathlib import Path

from O01.controller import run
from O02.budget import Budget, MODEL, local
from O02.failures import DATA

MISSING = "o02-missing-demo:latest"


def demo(case):
    pending = True

    def backend(body, timeout):
        nonlocal pending
        if "trial" in body["format"]["properties"]:
            if case == "missing_model":
                body = dict(body, model=MISSING)
            if case == "injected_timeout" and pending:
                pending = False
                raise TimeoutError()
        return local(body, timeout)

    budget = Budget(backend, steps=1 if case == "one_step" else 6)
    return run(DATA, budget=budget)


if __name__ == "__main__":
    logs = {key: demo(key) for key in ("missing_model", "injected_timeout", "one_step")}
    for name, row in logs.items():
        print(name, row["status"], row["summary"], row["errors"], row["budget"]["retries"])
    evidence = dict(model=MODEL, missing_model_name=MISSING, source="A01/snapshot.json", runs=logs)
    Path(__file__).with_name("demo.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf8")
