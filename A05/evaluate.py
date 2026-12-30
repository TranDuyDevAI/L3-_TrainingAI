"""Compare full history and just-in-time context on the same AUTO_320 tasks."""
import json
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
MODEL = "qwen3:4b"
SOURCE = "A01/snapshot.json"
STEPS = {
    "stop": ("Return the current stop status.", ["plateau", "failed", "budget"]),
    "compare": ("Did any trial AP strictly exceed best_ap? Return yes or no.", ["yes", "no"]),
}


def read(name):
    return json.loads((HERE.parent / name).read_text(encoding="utf8"))


def history():
    return {path: read(path)[key]["events"] for path, key in
            [("A02/first_checkpoint.json", "state"), ("A04/plan.json", "agent")]}


def context(step, data, full=False):
    if full:
        return {"prior_events": history(), "current": data}
    if step == "stop":
        return {"current": {"status": data["summary"]["status"]}}
    if step == "compare":
        return {"current": {"best_ap": data["summary"]["best_ap"],
                            "trials": data["trials"]}}
    raise ValueError(step)


def ask(step, inputs):
    question, choices = STEPS[step]
    prompt = ("AUTO_320. Use only current evidence. " + question +
              " Return JSON only. /no_think\n" + json.dumps(inputs, separators=(",", ":")))
    schema = dict(type="object", required=["answer"], additionalProperties=False,
                  properties={"answer": {"type": "string", "enum": choices}})
    body = dict(model=MODEL, prompt=prompt, stream=False, think=False, format=schema,
                options=dict(seed=42, temperature=0, num_ctx=4096, num_predict=48))
    req = Request("http://127.0.0.1:11434/api/generate", json.dumps(body).encode(),
                  {"Content-Type": "application/json"})
    with urlopen(req, timeout=90) as response:
        result = json.load(response)
    counts = [result["prompt_eval_count"], result["eval_count"]]
    if result["done_reason"] != "stop" or any(type(n) != int or n <= 0 for n in counts):
        raise ValueError("Incomplete inference or missing token counts")
    output = json.loads(result["response"])
    if output not in [{"answer": v} for v in choices]:
        raise ValueError("Invalid answer")
    return dict(prompt=prompt, input_tokens=counts[0], output_tokens=counts[1], **output)


def evaluate(data, call=ask):
    best = data["summary"]["best_ap"]
    peak = max(data["trials"])
    expected = dict(stop=data["summary"]["status"], compare="yes" if peak > best else "no")
    rows = {}
    for step in STEPS:
        pair = {mode: call(step, context(step, data, mode == "before"))
                for mode in ("before", "after")}
        if any(row["answer"] != expected[step] for row in pair.values()):
            raise ValueError(f"Answer mismatch at {step}")
        rows[step] = pair
    totals = {mode: sum(pair[mode]["input_tokens"] for pair in rows.values())
              for mode in ("before", "after")}
    report = dict(model=MODEL, source=SOURCE, steps=rows, input_tokens=totals,
                  reduction_pct=round(100 * (1 - totals["after"] / totals["before"]), 2))
    memory = dict(run="AUTO_320", source=SOURCE, stop=expected["stop"],
                  trial_beats_best=expected["compare"], best_ap=best, max_trial_ap=peak,
                  best_epoch=data["summary"]["best_epoch"],
                  decision="review_candidate" if peak > best else "retain_incumbent")
    return report, memory


if __name__ == "__main__":
    report, memory = evaluate(read(SOURCE))
    for filename, obj in [("tokens.json", report), ("memory.json", memory)]:
        (HERE / filename).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf8")
    print(report["input_tokens"], report["reduction_pct"], memory["decision"])
