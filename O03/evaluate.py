import json
from pathlib import Path
from O01.controller import run
from O02.budget import Budget, MODEL

HERE = Path(__file__).resolve().parent
SNAPSHOT = json.loads((HERE.parent / "A01/snapshot.json").read_bytes())
CASES = [
    ("AUTO_320", SNAPSHOT, "plateau", 3),
    ("tie", dict(summary=dict(status="budget", stale=0), trials=[0.3, 0.8, 0.8]), "budget", 2),
    ("close", dict(summary=dict(status="failed", stale=1), trials=[0.500001, 0.500002]), "failed", 2),
    ("first", dict(summary=dict(status="plateau", stale=4), trials=[0.95, 0.4, 0.6]), "plateau", 1),
    ("middle", dict(summary=dict(status="budget", stale=0), trials=[0.741, 0.742, 0.740]), "budget", 2),
]


def baseline(data):
    budget = Budget()
    fields = dict(reason=dict(type="string", enum=["plateau", "budget", "failed"]),
                  trial=dict(type="integer", enum=list(range(1, len(data["trials"])+1))))
    spec = dict(task="Copy summary.status verbatim into reason. Compare the numeric values in trials and return the position of the largest value as trial. Positions start at 1. First wins ties.",
                context=data, output_schema=dict(type="object", properties=fields,
                                                required=list(fields), additionalProperties=False))
    answer, error = budget.call("single", spec)
    return dict(answer=answer, error=error, budget=budget.report())


def evaluate():
    rows = []
    for name, data, reason, trial in CASES:
        gold = dict(reason=reason, trial=trial)
        single = baseline(data)
        multi = run(data)
        answer = {k: v for c in multi["claims"].values() for k, v in c["answer"].items()}
        row = dict(name=name, data=data, gold=gold, baseline=single, orchestrated=multi,
                   single_ok=single["answer"] == gold and type(single["answer"]["trial"]) is int,
                   multi_ok=answer == gold and multi["status"] == "verified")
        rows.append(row)
        print(name, single["answer"], answer, flush=True)
    totals = {}
    for key, flag in [("baseline", "single_ok"), ("orchestrated", "multi_ok")]:
        totals[key] = dict(correct=sum(row[flag] for row in rows))
        for field in ("steps", "charged_tokens", "credits", "elapsed_ms"):
            totals[key][field] = round(sum(row[key]["budget"][field] for row in rows), 2)
    print(totals)
    (HERE / "results.json").write_text(json.dumps(dict(model=MODEL, totals=totals, cases=rows),
                                                indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    evaluate()
