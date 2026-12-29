"""Select Ollama effort from the frozen sweep and serve validated reports."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from jsonschema import ValidationError
from evaluate import CASES, ROUTES, check, model

HERE = Path(__file__).parent


def select(data):
    stats = {(r, t): dict(correct=0, invalid=0, tokens=0) for r in ROUTES for t in (False, True)}
    pending = {(i, t) for i in range(1, len(CASES)+1) for t in (False, True)}
    for row in data["results"]:
        i, think = row["case"], row["think"]
        if type(think) is not bool or (i, think) not in pending:
            raise ValueError("unexpected or repeated case")
        pending.remove((i, think))
        route, lines, gold = CASES[i-1]
        if (route, lines, gold) != (row["route"], row["lines"], row["gold"]):
            raise ValueError("case mismatch")
        score = stats[route, think]
        score["tokens"] += row["tokens"]
        try:
            if row["finish"] != "stop":
                raise ValueError("incomplete")
            answer = check(row["raw"], route, lines)
            score["correct"] += (gold is None if answer["status"] == "cannot_extract"
                                 else answer["value"] == gold)
        except (ValueError, ValidationError):
            score["invalid"] += 1
    if pending:
        raise ValueError("incomplete sweep")
    def rank(s):
        return -s["correct"], s["invalid"], s["tokens"]
    return {r: min((False, True), key=lambda t: rank(stats[r, t])) for r in ROUTES}


def serve(route, lines, data, call=model):
    think = select(data)[route]
    response = call(data["model"], route, lines, 2 if think else 1)
    if response["finish"] != "stop":
        raise ValueError("Incomplete output")
    answer = check(response["raw"], route, lines)
    result = dict(route=route, lines=lines, model=data["model"], think=think,
                  tokens=response["tokens"], finish=response["finish"], answer=answer)
    if route == "compare":
        audit = ET.Element("audit")
        # Only public source quotes and a reproducible check, never model internals.
        ET.SubElement(audit, "thinking", kind="verification", rule="b-minus-a").text = json.dumps(answer["evidence"])
        ET.SubElement(audit, "answer").text = json.dumps(answer)
        result["audit"] = ET.tostring(audit, encoding="unicode")
    return result


if __name__ == "__main__":
    data = json.loads((HERE / "ollama_results.json").read_text(encoding="utf8"))
    samples = [("lookup", ["a val_auc=0.87"]), ("compare", ["a val_auc=0.71", "b val_auc=0.79"])]
    results = [serve(r, lines, data) for r, lines in samples]
    print(results)
    (HERE / "live.json").write_text(json.dumps(results, indent=2) + "\n")
