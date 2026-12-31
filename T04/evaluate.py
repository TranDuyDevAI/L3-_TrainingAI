"""Selection evaluation only. Never dispatch a model proposal."""
import json
from pathlib import Path
from urllib.request import Request, urlopen
from jsonschema import Draft202012Validator
from T03.server import SCHEMA

HERE = Path(__file__).resolve().parent
MODEL = "qwen3:4b"
OPTIONS = dict(temperature=0, seed=42, num_predict=96)
SNAP = json.loads((HERE.parent / "A01/snapshot.json").read_bytes())


def get_run_summary(run):
    if run != "AUTO_320":
        raise ValueError("Unknown run")
    return SNAP["summary"].copy()


def get_trial_ap(trial):
    if type(trial) != int or not 1 <= trial <= len(SNAP["trials"]):
        raise ValueError("Unknown trial")
    return SNAP["trials"][trial - 1]


def schema(key, rule):
    return dict(type="object", required=[key], properties={key: rule}, additionalProperties=False)


SCHEMAS = {"get_split_summary": SCHEMA,
           "get_run_summary": schema("run", {"const": "AUTO_320"}),
           "get_trial_ap": schema("trial", dict(type="integer", minimum=1, maximum=3)),
           "none": dict(type="object", maxProperties=0)}

PROMPT = """Route one English or Vietnamese request. Return exactly one JSON object with tool and args.
Choose only among these operations:
- get_split_summary: aggregate image counts or patient overlap for a training or validation dataset. args {"split":"train"} or {"split":"validation"} (val = validation).
- get_run_summary: existing AUTO_320 training run stop reason, best epoch, best AP or consecutive stale count. args {"run":"AUTO_320"}.
- get_trial_ap: AP score of a specific numbered trial (lượt thử, lần thử) in AUTO_320. args {"trial":1} with integer 1, 2 or 3, using the requested number.
- none: concepts, chat, unsupported tasks, modifying data, starting training, private records. args {}.
Return only {"tool":"chosen_name","args":{...}}. No explanation. /no_think
Request: """


FORMAT = dict(type="object", required=["tool", "args"], additionalProperties=False,
              properties={"tool": {"type":"string", "enum":list(SCHEMAS)},
                          "args":{"type":"object", "properties":{
                              "split":{"type":"string"}, "trial":{"type":"integer"},
                              "run":{"type":"string"}}, "additionalProperties":False}})


def ask(question):
    body = dict(model=MODEL, options=OPTIONS, prompt=PROMPT + question,
                stream=False, think=False, format=FORMAT)
    request = Request("http://127.0.0.1:11434/api/generate", json.dumps(body).encode(),
                      {"Content-Type": "application/json"})
    with urlopen(request, timeout=60) as response:
        reply = json.load(response)
    return dict(raw=reply["response"], stop=reply["done_reason"],
                tokens=[reply["prompt_eval_count"], reply["eval_count"]])


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate key")
    return dict(pairs)


def grade(case, reply):
    try:
        obj = json.loads(reply["raw"], object_pairs_hook=unique)
        if reply["stop"] != "stop" or not isinstance(obj, dict) or not isinstance(obj.get("tool"), str):
            raise ValueError()
    except (ValueError, TypeError):
        obj = {}
    name = obj.get("tool")
    valid = (name in SCHEMAS and set(obj) == {"tool", "args"}
             and Draft202012Validator(SCHEMAS[name]).is_valid(obj["args"]))
    selected = name == case["tool"]
    return dict(id=case["id"], predicted=name, selected=selected, valid=valid,
                exact=selected and valid and obj["args"] == case["args"], **reply)


def metrics(cases, rows):
    if not cases or [c["id"] for c in cases] != [r["id"] for r in rows]:
        raise ValueError("Incomplete or misaligned set")
    calls = [r for r in rows if r["predicted"] not in (None, "none")]
    required = [r for c,r in zip(cases, rows) if c["tool"] != "none"]
    abstain = [r for c,r in zip(cases, rows) if c["tool"] == "none"]

    def score(group, field):
        n = sum(row[field] for row in group)
        return [n, len(group), round(100*n/len(group), 2) if group else 0]

    return dict(selection=score(rows, "selected"), validity=score(calls, "valid"),
                required_exact=score(required, "exact"), abstain=score(abstain, "exact"),
                exact=score(rows, "exact"))


if __name__ == "__main__":
    cases = json.loads((HERE / "cases.json").read_bytes())
    rows = []
    for case in cases:
        row = grade(case, ask(case["question"]))
        rows.append(row)
        print(row["id"], ascii(row["raw"]) if not row["exact"] else "OK", flush=True)
    scores = metrics(cases, rows)
    print(scores)
    log = dict(model=MODEL, options=OPTIONS, prompt=PROMPT, format=FORMAT, scores=scores, rows=rows)
    (HERE / "results.json").write_text(json.dumps(log, indent=2) + "\n", encoding="utf8")
