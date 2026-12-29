"""Run all router versions on the frozen P02 set using local Ollama."""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
from evaluate import definitions, render_xml, words

HERE = Path(__file__).resolve().parent
MODELS = ("gemma3:1b", "qwen3:4b")
ROUND = 4 if "--round4" in sys.argv else 3 if "--round3" in sys.argv else 2
VERSIONS = ("2.0.0", "2.2.0") if ROUND == 4 else (f"{ROUND}.0.0", f"{ROUND}.1.0")
OPTIONS = dict(temperature=0, seed=42, num_predict=128)
SCHEMA = dict(type="object", additionalProperties=False, required=["evidence", "label"],
              properties={"evidence": {"type": "string"},
                          "label": {"type": "string", "enum": list(definitions)}})
FRESH = "--fresh" in sys.argv
if FRESH and ROUND != 4:
    raise ValueError("Use --round4 with --fresh")
FILE = HERE / ("fresh.json" if FRESH else f"round{ROUND}.json")


def prompts(log):
    variants = [render_xml("router", v, log=log).replace("\r\n", "\n") for v in VERSIONS]
    for index, xml in enumerate(variants):
        if re.sub(r"<examples>.*?</examples>", "<examples></examples>", xml, flags=re.S) != variants[0]:
            raise ValueError("Unexpected change outside examples")
        pairs = ET.fromstring(xml).findall("examples/pair")
        if len(pairs) != (0, 5 if ROUND >= 3 else 4)[index]:
            raise ValueError("Wrong example count")
        for pair in pairs:
            if words(log) == words(pair.findtext("input")):
                raise ValueError("Duplicate example")
            example = json.loads(pair.findtext("output"))
            if example["label"] not in definitions:
                raise ValueError("Unknown output")
            if example["evidence"] != pair.findtext("input"):
                raise ValueError("Unquoted evidence")
    return variants


def api(path, body=None):
    req = Request("http://127.0.0.1:11434/api/" + path,
                  json.dumps(body).encode() if body else None, {"Content-Type": "application/json"})
    with urlopen(req, timeout=180) as response:
        return json.load(response)


def main():
    raw = (HERE / ("fresh.csv" if FRESH else "holdout.csv")).read_text(encoding="utf8")
    digest = hashlib.sha256(raw.encode()).hexdigest()
    expected = "8dd3f5d8c9782026afec7c2aa45c0a68658b7d2082b7f6936fb8e66f671e3bf0" if FRESH else "cf8ea320e6fb817329b337e48f5f46a93daab2160abe94b3a4f2f67a095c2e20"
    if digest != expected:
        raise ValueError("Holdout changed")
    rows = list(csv.DictReader(raw.splitlines()))
    inputs = [prompts(row["log"]) for row in rows]
    hashes = [hashlib.sha256(x.encode()).hexdigest() for group in inputs for x in group]
    if "--verify" in sys.argv:
        data = json.loads(FILE.read_text(encoding="utf8"))
        if data["hashes"] != hashes or data["holdout"] != digest:
            raise ValueError("Different prompts or holdout")
    else:
        tags = {m["name"]: m["digest"] for m in api("tags")["models"]}
        data = dict(hashes=hashes, holdout=digest, versions=VERSIONS, options=OPTIONS, schema=SCHEMA,
                    digests={m: tags[m] for m in MODELS}, answers={})
        for model in MODELS:
            answers = data["answers"][model] = []
            for row, group in zip(rows, inputs):
                replies = []
                for text in group:
                    body = dict(model=model, prompt=text, options=OPTIONS, format=SCHEMA, stream=False)
                    if model.startswith("qwen"):
                        body["think"] = False
                    reply = api("generate", body)
                    replies.append(dict(raw=reply["response"], finish=reply.get("done_reason")))
                answers.append(replies)
                print(model, row["id"])
        FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    summarize(data, rows)


def score(response, row):
    try:
        if response.get("finish") != "stop":
            return "INVALID", False, False
        obj = json.loads(response["raw"])
    except json.JSONDecodeError:
        return "INVALID", False, False
    if (not isinstance(obj, dict) or set(obj) != {"evidence", "label"}
            or not isinstance(obj["evidence"], str) or not isinstance(obj["label"], str) or obj["label"] not in definitions):
        return "INVALID", False, False
    return obj["label"], obj["label"] == row["label"], obj["evidence"] == row["log"]


def summarize(data, rows):
    if data["options"] != OPTIONS or set(data["answers"]) != set(MODELS):
        raise ValueError("Unexpected models or options")
    if data["schema"] != SCHEMA or tuple(data["versions"]) != VERSIONS:
        raise ValueError("Different schema or versions")
    columns = []
    for v in range(2):
        for m in MODELS:
            values = [score(pair[v], row) for pair, row in zip(data["answers"][m], rows, strict=True)]
            columns.append(values)
            print(VERSIONS[v], m, "valid / correct / exact quote / both",
                  sum(x != "INVALID" for x, _, _ in values), sum(h for _, h, _ in values),
                  sum(e for _, _, e in values), sum(h and e for _, h, e in values))
        pairs = list(zip(*columns[-2:]))
        print("same valid label", sum(a[0] == b[0] != "INVALID" for a, b in pairs),
              "both correct", sum(a[1] and b[1] for a, b in pairs))
    for i, row in enumerate(rows):
        cells = [col[i][0] + ("" if col[i][2] else "!") for col in columns]
        print("|", " | ".join([row["id"], row["label"], *cells]), "|")


if __name__ == "__main__":
    main()
