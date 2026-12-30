"""A07: two isolated Ollama requests, followed by a deterministic join."""
import json
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
MODEL = "qwen3:4b"
SOURCE = "A01/snapshot.json"


def job(task, data, key, kind, choices):
    schema = dict(type="object", additionalProperties=False, required=[key],
                  properties={key: dict(type=kind, enum=choices)})
    return dict(task=task, context=data, output_schema=schema)


def split(data):
    summary = data["summary"]
    trials = data["trials"]
    scores = [round(ap * 100000) for ap in trials]
    unit = "ap_per_100000"
    if len(set(scores)) < len(set(trials)):
        # Preserve order when distinct APs round to the same integer.
        values = [Decimal(str(ap)) for ap in trials]
        places = max(5, max(-v.as_tuple().exponent for v in values))
        scores = [int(v.scaleb(places)) for v in values]
        unit = f"ap_per_{10 ** places}"
    return {
        "stop_reader": job("Extract the logged termination status.",
                           {"status": summary["status"], "stale": summary["stale"]},
                           "reason", "string", ["plateau", "budget", "failed"]),
        "trial_ranker": job("Choose the trial with the highest integer score. Return its trial number. First wins ties.",
                            {unit: [{"trial": i, "score": score}
                                    for i, score in enumerate(scores, 1)]}, "trial", "integer",
                            list(range(1, len(trials) + 1))),
    }


def infer(spec):
    prompt = spec["task"] + " Return JSON only. /no_think\n" + json.dumps(spec["context"])
    body = dict(model=MODEL, prompt=prompt, stream=False, think=False,
                format=spec["output_schema"], options=dict(seed=42, temperature=0, num_predict=64))
    request = Request("http://127.0.0.1:11434/api/generate", json.dumps(body).encode(),
                      {"Content-Type": "application/json"})
    with urlopen(request, timeout=90) as response:
        reply = json.load(response)
    if reply.get("done_reason") != "stop":
        raise ValueError("Incomplete response")
    return json.loads(reply["response"])


def worker(spec, call):
    start = time.monotonic_ns()
    answer = call(spec)
    key, rule = next(iter(spec["output_schema"]["properties"].items()))
    expected_type = {"string": str, "integer": int}[rule["type"]]
    if (type(answer) is not dict or set(answer) != {key}
            or type(answer[key]) is not expected_type or answer[key] not in rule["enum"]):
        raise ValueError("Invalid subagent output")
    return dict(assignment=spec, answer=answer, start_ns=start, end_ns=time.monotonic_ns())


def run(data, call=infer):
    trace_id = uuid.uuid4().hex
    start = time.monotonic_ns()
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = {name: pool.submit(worker, task, call) for name, task in split(data).items()}
        results = {name: f.result() for name, f in futures.items()}
    joined = time.monotonic_ns()
    for row in results.values():
        for k in ("start_ns", "end_ns"):
            row[k] -= start
    reason = results["stop_reader"]["answer"]["reason"]
    index = results["trial_ranker"]["answer"]["trial"]
    summary, trials = data["summary"], data["trials"]
    if reason != summary["status"] or index != trials.index(max(trials)) + 1:
        raise ValueError("Subagent answer contradicts source")
    peak = trials[index - 1]
    final = dict(reason=reason, best_trial=index, trial_ap=peak, best_ap=summary["best_ap"],
                 decision="review_candidate" if peak > summary["best_ap"] else "retain_incumbent")
    return dict(trace_id=trace_id, source=SOURCE, model=MODEL, children=results,
                join_ns=joined-start, verified_result=final)


if __name__ == "__main__":
    log = run(json.loads((HERE.parent / SOURCE).read_text(encoding="utf8")))
    (HERE / "delegation.json").write_text(json.dumps(log, indent=2) + "\n", encoding="utf8")
    print(log["verified_result"])
