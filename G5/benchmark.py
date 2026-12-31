"""Paired ablation. A single arm reuses exactly the proposal seen by the supervisor."""
import json
from itertools import permutations
from pathlib import Path
from M03.reconcile import run, validate, MODEL

HERE = Path(__file__).resolve().parent


def cases():
    data = json.loads((HERE.parent / "A01/snapshot.json").read_bytes())
    values = list(permutations(data["trials"])) + [
        (0.4, 0.4, 0.2), (0.1, 0.2, 0.2), (0.31, 0.310001, 0.309999), (0.8, 0.7, 0.9)]
    return [dict(data, trials=list(row)) for row in values]


def score(data, workers):
    validate(data)
    if type(workers) is not dict or set(workers) != {"raw", "scaled"}:
        raise ValueError("incomplete team")
    trials = data["trials"]
    expected = trials.index(max(trials)) + 1
    results = {}
    for name, message in workers.items():
        if type(message) is not dict or set(message) != {"answer", "usage"}:
            raise ValueError("invalid envelope")
        answer, usage = message["answer"], message["usage"]
        if (type(answer) is not dict or set(answer) != {"trial"} or
                type(answer["trial"]) is not int or not 1 <= answer["trial"] <= len(trials)):
            raise ValueError("invalid proposal")
        if type(usage) is not list or len(usage) != 2 or any(type(n) is not int or n <= 0 for n in usage):
            raise ValueError("invalid usage")
        results[name] = dict(correct=answer["trial"] == expected, tokens=sum(usage))
    # Credit only a verified proposal. Never substitute the grader's index if both missed.
    accepted = [name for name, result in results.items() if result["correct"]]
    results["team"] = dict(correct=bool(accepted), tokens=sum(r["tokens"] for r in results.values()),
                           accepted=accepted, status="verified" if accepted else "review")
    return results


def summarize(rows):
    totals = {}
    for arm in ("raw", "scaled", "team"):
        totals[arm] = {key: sum(r["scores"][arm][key] for r in rows) for key in ("correct", "tokens")}
    return totals


if __name__ == "__main__":
    rows = []
    for data in cases():
        trace = run(data)
        workers = {k: dict(answer=v["answer"], usage=v["usage"]) for k,v in trace["workers"].items()}
        rows.append(dict(trace_id=trace["trace_id"], data=data, workers=workers, scores=score(data, workers)))
    report = dict(model=MODEL, totals=summarize(rows), rows=rows)
    print(report["totals"])
    (HERE / "results.json").write_text(json.dumps(report, indent=2) + "\n")
