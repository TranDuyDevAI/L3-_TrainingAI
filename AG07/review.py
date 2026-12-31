"""Check factual fields and persisted output before asking for editorial review."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
from AG06.planner import run

HERE = Path(__file__).resolve().parent
LABELS = ("AP", "Highest trial AP compared with incumbent AP")
VERDICTS = ("clear", "expand_label")


def judge(row):
    prompt = ("Review chart label clarity for a new reader. Does label identify both "
              "the highest trial AP and incumbent AP? Return clear if yes, expand_label otherwise. "
              "/no_think\n" + json.dumps(row["label"]))
    body = dict(model="qwen3:4b", prompt=prompt, stream=False, think=False,
                options=dict(temperature=0, seed=42, num_predict=48),
                format=dict(type="object", required=["verdict"], additionalProperties=False,
                            properties=dict(verdict=dict(type="string", enum=VERDICTS))))
    req = Request("http://127.0.0.1:11434/api/generate", json.dumps(body).encode(),
                  {"Content-Type": "application/json"})
    with urlopen(req, timeout=60) as res:
        reply = json.load(res)
    if reply["done_reason"] != "stop":
        raise ValueError("incomplete")
    return json.loads(reply["response"])["verdict"]


def check(row, truth, path):
    if (type(row) is not dict or set(row) != {"label", *truth}
            or row["label"] not in LABELS or any(type(row[k]) != type(v) for k, v in truth.items())):
        return "schema", "Rebuild typed fields and use an approved label"
    for key, value in truth.items():
        if row[key] != value:
            return "facts", f"Set {key} to {value} from verified evidence"
    if row["label"] == LABELS[0]:
        return "label", "Replace AP with " + LABELS[1]
    path.write_text(json.dumps(row))
    if path.read_bytes() != json.dumps(row).encode():
        return "readback", "Discard changed file and rewrite from verified fields"
    return "passed", None


def review(evaluate=judge, *, inject_error=False):
    plan = run()
    if plan["status"] != "done":
        return dict(status="human_review", reason="missing_evidence", rounds=[])
    facts = plan["facts"]
    truth = dict(peak=max(facts["trials"]), incumbent=facts["summary"]["best_ap"],
                 improved=facts["compare"])
    row = dict(truth, improved=truth["improved"] ^ inject_error, label=LABELS[0])
    rounds = []
    with TemporaryDirectory() as tmp:
        for number in range(1, 4):
            gate, feedback = check(row, truth, Path(tmp) / "draft.json")
            event = dict(round=number, draft=row.copy(), gate=gate, verdict=None)
            rounds.append(event)
            if gate == "passed":
                try:
                    verdict = evaluate(row.copy())
                    if verdict not in VERDICTS:
                        raise ValueError("invalid verdict")
                except (ValueError, KeyError, TypeError, OSError):
                    return dict(status="human_review", reason="judge_error", rounds=rounds)
                event["verdict"] = verdict
                if verdict == "clear":
                    return dict(status="accepted", result=row, rounds=rounds)
                feedback = "Replace AP with " + LABELS[1]
            event["feedback"] = feedback
            if number < 3:
                if gate in ("passed", "label"):
                    row["label"] = LABELS[1]
                else:
                    row = dict(truth, label=row["label"])
    return dict(status="human_review", reason="round_limit", rounds=rounds)


if __name__ == "__main__":
    logs = {"qwen3:4b": review(inject_error=True), "fixture_always_revise": review(lambda _: "expand_label", inject_error=True)}
    (HERE / "rounds.json").write_text(json.dumps(logs, indent=2) + "\n")
    print(logs["qwen3:4b"])
