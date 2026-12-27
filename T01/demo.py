"""Run from repository root. The host keeps metadata local."""
import json
from pathlib import Path
from urllib.request import Request, urlopen

from host import CALL, NAME, TOOL, dispatch, unique


def propose(question):
    payload = dict(model="qwen3:4b", think=False, stream=False, format=CALL,
                   options=dict(temperature=0, seed=42, num_predict=256),
                   messages=[{"role":"system","content":"Propose one function as JSON. " + json.dumps(TOOL)}, {"role":"user","content":question}])
    req = Request("http://127.0.0.1:11434/api/chat", json.dumps(payload).encode(),
                  {"Content-Type":"application/json"})
    with urlopen(req, timeout=180) as response:
        message = json.load(response, object_pairs_hook=unique)["message"]
    return message["content"]

if __name__ == "__main__":
    question = "Use get_split_summary to look up the validation split of NIH ChestX-ray14."
    bad = {"name": NAME, "arguments": {"split": "val"}}
    good = propose(question)
    rows = []
    for source, call in [("negative fixture", json.dumps(bad)), ("Ollama qwen3:4b", good)]:
        reply = dispatch(call)
        print(source, call, reply)
        rows.append(dict(source=source, call=json.loads(call, object_pairs_hook=unique), response=reply))
    if (rows[0]["response"].get("error", {}).get("code") != "INVALID_ARGUMENTS"
            or rows[1]["response"].get("result", {}).get("split") != "validation"):
        raise RuntimeError("Unexpected outcome, preserving previous evidence")
    Path(__file__).with_name("calls.json").write_text(
        json.dumps(dict(question=question, calls=rows), indent=2)+"\n", encoding="utf8")
