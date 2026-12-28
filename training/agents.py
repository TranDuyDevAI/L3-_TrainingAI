"""Local role calls. Only aggregate metrics and candidate parameters leave Python."""
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
MODEL = "qwen3:4b"
# learning rate, oversampling, weight decay
OPTIONS = {"A": (3e-6, 0., .01), "B": (8e-6, .05, .005),
           "C": (1.5e-5, .1, .01), "D": (2e-6, .1, .001),
           "E": (1e-5, 0., .005), "F": (5e-6, .05, .02)}


def validate(reply, choices):
    if (not isinstance(reply, dict) or set(reply) != {"choice", "reason"}
            or not isinstance(reply["choice"], str) or reply["choice"] not in choices
            or not isinstance(reply["reason"], str) or not 1 <= len(reply["reason"].strip()) <= 800):
        raise ValueError("Invalid agent response")
    return reply


def ask(role, context, choices):
    prompt = (ROOT / ".agents/skills" / ("xray-" + role) / "SKILL.md").read_text(encoding="utf8")
    schema = {"type": "object", "properties": {
        "choice": {"type": "string", "enum": list(choices)},
        "reason": {"type": "string", "maxLength": 800}},
        "required": ["choice", "reason"], "additionalProperties": False}
    if role == "reviewer":
        changes = {k: round((context["peak"][k] - context["incumbent"][k]) * 100, 6)
                   for k in context["peak"] if k.startswith("macro_")}
        context = dict(delta_percentage_points=changes, **context)
        prompt += " A negative macro_ap delta means regress even if F1 rises. A positive delta means improve."
    payload = dict(model=MODEL, stream=False, think=False, keep_alive=0,
                   options={"temperature": 0, "num_predict": 400}, format=schema,
                   messages=[dict(role="system", content=prompt + "\nUse Vietnamese for reason, maximum two sentences."),
                             dict(role="user", content=json.dumps(context, allow_nan=False))])
    request = Request("http://127.0.0.1:11434/api/chat", data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=240) as response:
        answer = json.load(response)["message"]["content"]
    return validate(json.loads(answer), choices)


def cached(path, role, context, choices):
    inputs = json.loads(json.dumps(context, allow_nan=False))
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf8"))
        if saved["inputs"] != inputs or saved["role"] != role:
            raise ValueError("Agent context changed")
        return validate(saved["reply"], choices)
    reply = ask(role, inputs, choices)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(dict(role=role, model=MODEL, inputs=inputs, reply=reply),
                              indent=2, ensure_ascii=False), encoding="utf8")
    tmp.replace(path)
    return reply


def plan(out, i, state):
    used = {t["choice"] for t in state["trials"]}
    available = {k: dict(lr=v[0], oversampling=v[1], weight_decay=v[2])
                 for k, v in OPTIONS.items() if k not in used}
    context = dict(incumbent=state["best"], history=state["trials"], available=available)
    if "previous" in state:
        context["previous"] = state["previous"]
    return cached(out / f"plan{i}.json", "planner", context, available)


def review(path, incumbent, scores):
    rows = json.loads((path / "metrics.json").read_text())
    trend = [{k: row[k] for k in scores} for row in rows]
    reply = cached(path / "review.json", "reviewer",
                   dict(incumbent=incumbent, peak=scores, epochs=trend),
                   ["improve", "tie", "regress"])
    delta = scores["macro_ap"] - incumbent["macro_ap"]
    verdict = "improve" if delta > 0 else "regress" if delta < 0 else "tie"
    return dict(verdict=verdict, agent_agrees=reply["choice"] == verdict,
                feedback=reply["reason"] if reply["choice"] == verdict else "Ignore inconsistent review")
