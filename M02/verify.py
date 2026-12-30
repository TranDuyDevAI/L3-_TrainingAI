"""Recheck the child response without relying on its conclusions."""
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = "A01/snapshot.json"
MEMORY = "A05/memory.json"


def audit(raw, memory_raw):
    data = json.loads(raw)
    summary, trials = data["summary"], data["trials"]
    best = summary["best_ap"]
    if not trials or any(type(v) not in (int, float) or not math.isfinite(v)
                         or not 0 <= v <= 1 for v in [best, *trials]):
        raise ValueError("Invalid AP")
    index, peak = max(enumerate(trials, 1), key=lambda pair: pair[1])
    decision = "review_candidate" if peak > best else "retain_incumbent"
    expected = dict(run="AUTO_320", source=SOURCE, stop=summary["status"],
                    best_epoch=summary["best_epoch"], best_ap=best, max_trial_ap=peak,
                    trial_beats_best="yes" if peak > best else "no", decision=decision)
    memory = json.loads(memory_raw)
    diff = sorted(k for k in set(expected) | set(memory)
                  if k not in memory or k not in expected or type(memory[k]) != type(expected[k])
                  or memory[k] != expected[k])
    return dict(contract_id="XR-320-01", status="mismatch" if diff else "verified",
                best_trial=index, best_ap=best, max_trial_ap=peak,
                delta_pp=round((peak - best) * 100, 6), decision=decision, mismatches=diff,
                evidence={SOURCE: hashlib.sha256(raw).hexdigest(),
                          MEMORY: hashlib.sha256(memory_raw).hexdigest()})


def verify(reply, raw, memory):
    if reply.get("status") == "blocked":
        raise ValueError("Child blocked")
    expected = audit(raw, memory)
    if json.dumps(reply, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError("Response or evidence mismatch")
    return expected["status"]


if __name__ == "__main__":
    reply = json.loads((HERE / "result.json").read_bytes())
    # Reconstruct the original Windows checkout bytes for Git LF checkouts.
    def windows_bytes(name):
        raw = (HERE.parent / name).read_bytes()
        return raw if b"\r\n" in raw else raw.replace(b"\n", b"\r\n")

    print(verify(reply, windows_bytes(SOURCE), windows_bytes(MEMORY)))
