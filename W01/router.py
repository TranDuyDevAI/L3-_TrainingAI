"""Only synthetic or sanitized, single-line XRayAI logs."""
import hashlib
import json
from pathlib import Path
import random
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
PINS = json.loads((ROOT / "P02/xray/round4.json").read_text(encoding="utf8"))["digests"]
TEMPLATE = ROOT / "G1/pe18/router.2.2.0.xml"
RULES = {"MEMORY": r"cuda|vram|out of memory|bộ nhớ",
         "LABEL": r"target|finding|label|nhãn",
         "SPLIT": r"patient|subject|leakage|bệnh nhân",
         "REVIEW": r"epoch|checkpoint|validation loss|lưu trọng số"}
NEXT = dict(MEMORY="Inspect GPU memory", LABEL="Verify label mapping",
            SPLIT="Audit patient overlap", REVIEW="Review training metrics")
SCHEMA = dict(type="object", additionalProperties=False, required=["evidence", "label"],
              properties=dict(evidence=dict(type="string"), label=dict(type="string", enum=list(RULES))))
THRESHOLD = .8


def validate(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 256 or not text.isprintable():
        raise ValueError("invalid_input")


def request(path, payload=None):
    req = Request("http://127.0.0.1:11434/api/" + path,
                  None if payload is None else json.dumps(payload).encode(),
                  {"Content-Type": "application/json"})
    with urlopen(req, timeout=40) as response:
        return json.load(response)


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate_key")
    return dict(pairs)


def classify(text, model):
    from xml.sax.saxutils import escape
    validate(text)
    source = TEMPLATE.read_text(encoding="utf8")
    prompt = source.replace("$log", escape(text))
    if model not in PINS:
        raise ValueError("model")
    trace = dict(model=model, digest=PINS[model], template="router.2.2.0",
                 sha256=hashlib.sha256(source.encode()).hexdigest(), tokens=0)
    start = time.monotonic()
    for attempt in range(4):
        trace["attempts"] = attempt + 1
        try:
            tags = {m["name"]:m["digest"] for m in request("tags")["models"]}
            if tags.get(model) != PINS[model]:
                raise ValueError("pin")
            body = dict(model=model, stream=False, prompt=prompt, format=SCHEMA,
                        options=dict(temperature=0, seed=42, num_predict=128))
            if model.startswith("qwen"):
                body["think"] = False
            obj = request("generate", body)
            trace["tokens"] = obj["prompt_eval_count"] + obj["eval_count"]
            if obj.get("done_reason") != "stop":
                raise ValueError("truncated")
            out = json.loads(obj["response"], object_pairs_hook=unique)
            if (not isinstance(out, dict) or set(out) != {"label","evidence"}
                    or out["label"] not in RULES or out["evidence"] != text):
                raise ValueError("invalid_evidence")
            trace.update(label=out["label"], evidence_verified=True)
            break
        except (HTTPError, URLError, TimeoutError, ConnectionError) as exc:
            if isinstance(exc, HTTPError) and exc.code not in (429, 500, 502, 503, 504, 529):
                trace["error"] = "http"
                break
            if attempt == 3:
                trace["error"] = "unavailable"
                break
            time.sleep(.25 * 2**attempt + random.random()*.1)
        except (ValueError, TypeError, KeyError):
            trace["error"] = "invalid_stage"
            break
    trace["ms"] = round((time.monotonic()-start)*1000)
    return trace


def route(text, votes):
    validate(text)
    if not votes or any(v.get("evidence_verified") is not True or
                        v.get("label") not in RULES or "error" in v for v in votes):
        return dict(route="ESCALATE", reason="invalid_stage", confidence=0)
    labels = {v["label"] for v in votes}
    hits = {k for k,p in RULES.items() if re.search(p, text, re.I)}
    score = 1 if len(labels)==1 and hits==labels else .5 if hits else 0
    if score < THRESHOLD:
        return dict(route="ESCALATE", reason="uncertain", confidence=score)
    label = votes[0]["label"]
    return dict(route=label, confidence=score, next_check=NEXT[label],
                citation=hashlib.sha256(text.encode()).hexdigest())


if __name__ == "__main__":
    for line in ["CUDA out of memory", "unknown event", "patient overlap and CUDA failure"]:
        vote = classify(line, "qwen3:4b")
        print(json.dumps(dict(input=line, stage=vote, result=route(line,[vote]))))
