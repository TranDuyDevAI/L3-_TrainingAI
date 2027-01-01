import csv
import json
import time
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from W01.router import ROOT, classify, route, validate


BRANCH_TIMEOUT = 25


def bounded_classify(text, model, timeout=BRANCH_TIMEOUT):
    """Each branch has a process deadline independent of its sibling."""
    try:
        proc = subprocess.run([sys.executable, "-B", "-m", "W02.evaluate", "--branch", model],
                              input=json.dumps(text), text=True, capture_output=True,
                              cwd=ROOT, check=True, timeout=timeout)
        return json.loads(proc.stdout)
    except subprocess.TimeoutExpired:
        return dict(model=model, error="branch_timeout", tokens=0, usage_unknown=True, ms=round(timeout*1000))
    except (subprocess.SubprocessError, OSError, ValueError):
        return dict(model=model, error="branch_failure", tokens=0, usage_unknown=True)


def execute(text, dual=True):
    validate(text)
    models = ["qwen3:4b", "gemma3:1b"] if dual else ["qwen3:4b"]
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=2) as pool:
        votes = list(pool.map(lambda name: bounded_classify(text, name), models))
    return dict(votes=votes, result=route(text, votes), tokens=sum(v["tokens"] for v in votes),
                ms=round(1000*(time.monotonic()-start)))


def evaluate():
    with (ROOT/"P02/xray/fresh.csv").open(encoding="utf8") as stream:
        cases = list(csv.DictReader(stream))
    cases.extend([dict(id="U1",log="unknown event",label="ESCALATE"),
                  dict(id="U2",log="patient overlap and CUDA failure",label="ESCALATE")])
    report = {}
    for mode in ("single","dual"):
        rows = []
        for case in cases:
            run = execute(case["log"], mode=="dual")
            correct = run["result"]["route"] == case["label"] and not any("error" in v for v in run["votes"])
            rows.append(dict(case=case, correct=correct, **run))
        summary = dict(correct=sum(r["correct"] for r in rows), n=len(rows),
                       tokens=sum(r["tokens"] for r in rows), ms=sum(r["ms"] for r in rows))
        report[mode] = dict(summary=summary, rows=rows)
        print(mode,summary, [r["case"]["id"] for r in rows if not r["correct"]])
    Path(__file__).with_name("results.json").write_text(json.dumps(report,indent=2)+"\n")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--branch":
        print(json.dumps(classify(json.load(sys.stdin), sys.argv[2])))
    else:
        evaluate()

