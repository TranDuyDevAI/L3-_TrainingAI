"""Two isolated proposals and one evidence-based integration decision."""
import json
import math
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

from A07.delegate import split
from O02.budget import CAP, MODEL, local

HERE = Path(__file__).resolve().parent
SOURCE = "A01/snapshot.json"
OWNER = "TranDuyDevAI"


def proposals(data):
    scaled = split(data)["trial_ranker"]
    raw = dict(scaled, task="Return the 1-based index of the largest AP. First wins ties.",
               context={"trial_ap": data["trials"]})
    return {"raw": raw, "scaled": scaled}


def worker(spec, start, backend):
    prompt = spec["task"] + " Return JSON only. /no_think\n" + json.dumps(spec["context"])
    body = dict(model=MODEL, stream=False, think=False, prompt=prompt,
                format=spec["output_schema"], options=dict(seed=42, temperature=0, num_predict=CAP))
    before = time.monotonic_ns()
    reply = backend(body, 30)
    end = time.monotonic_ns()
    if "error" in reply:
        raise RuntimeError(reply["error"])
    return dict(request=body, answer=json.loads(reply["text"]), usage=reply["usage"],
                start_ns=before-start, end_ns=end-start)


def validate(data):
    trials = data["trials"]
    if not isinstance(trials, list) or not trials:
        raise ValueError("Missing trials")
    for ap in [*trials, data["summary"]["best_ap"]]:
        if type(ap) not in (float, int) or not math.isfinite(ap) or not 0 <= ap <= 1:
            raise ValueError("Invalid AP")


def reconcile(data, answers):
    validate(data)
    trials = data["trials"]
    if set(answers) != {"raw", "scaled"}:
        raise ValueError("Both worker responses required")
    for obj in answers.values():
        if (type(obj) is not dict or set(obj) != {"trial"} or type(obj["trial"]) != int
                or not 1 <= obj["trial"] <= len(trials)):
            raise ValueError("Invalid worker answer")
    # Resolve by original AP. A tie is decided by the first index.
    peak = max(trials)
    winner = trials.index(peak) + 1
    best = data["summary"]["best_ap"]
    checks = {}
    for name, obj in answers.items():
        i = obj["trial"] - 1
        checks[name] = dict(trial=i+1, evidence=f"/trials/{i}", ap=trials[i],
                            accepted=i+1 == winner, gap_pp=round((peak-trials[i])*100, 6))
    return dict(conflict=answers["raw"] != answers["scaled"], checks=checks,
                rule="Highest unrounded AP, first on exact ties. Verify even on agreement.",
                best_trial=winner, trial_ap=peak, incumbent_ap=best,
                delta_pp=round((peak-best)*100, 6),
                decision="review_candidate" if peak > best else "retain_incumbent")


def run(data, backend=local):
    validate(data)
    specs = proposals(data)
    start = time.monotonic_ns()
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = {name: pool.submit(worker, spec, start, backend) for name, spec in specs.items()}
        results = {name: job.result() for name, job in jobs.items()}
    joined = time.monotonic_ns() - start
    decision = reconcile(data, {key: row["answer"] for key, row in results.items()})
    return dict(trace_id=uuid4().hex, owner=OWNER, source=SOURCE, snapshot=data,
                workers=results, joined_ns=joined, resolution=decision)


if __name__ == "__main__":
    log = run(json.loads((HERE.parent / SOURCE).read_bytes()))
    print(json.dumps(log, indent=2))
