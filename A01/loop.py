"""Read-only XRayAI investigation via local Ollama. Standard library only."""
import json
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
MODEL = "qwen3:4b"
DATA = json.loads((HERE / "snapshot.json").read_text())
GOAL = "Explain why AUTO_320 stopped and check whether any trial beat the best AP."
LIMITS = dict(turns=6, tokens=12000, seconds=180)
ACTIONS = ["summary", "trials", "finish"]
SCHEMA = dict(type="object", required=["action", "answer"], additionalProperties=False,
              properties=dict(action=dict(type="string", enum=ACTIONS),
                              answer=dict(type="string", enum=["pending", "plateau", "budget", "failed"])))


def initial():
    return dict(goal=GOAL, turns=0, tokens=0, elapsed=0, events=[], facts={}, feedback="")


def prompt(s):
    return (s["goal"] + " Select ONE action. summary reads stop status and incumbent. "
            "trials reads trial APs. Fetch both once in any order. For a tool use answer=pending. "
            "Once both observed, finish with answer equal to the observed stop status. "
            "Return JSON only. /no_think\nObservations: " + json.dumps(s["facts"]) +
            "\nFeedback: " + s["feedback"])


def ollama(text, cap, timeout, available):
    schema = json.loads(json.dumps(SCHEMA))
    schema["properties"]["action"]["enum"] = available
    if "finish" not in available:
        schema["properties"]["answer"]["enum"] = ["pending"]
    payload = dict(model=MODEL, prompt=text, stream=False, think=False, format=schema,
                   options=dict(temperature=0, seed=42, num_predict=cap))
    req = Request("http://127.0.0.1:11434/api/generate", json.dumps(payload).encode(),
                  {"Content-Type": "application/json"})
    with urlopen(req, timeout=timeout) as res:
        obj = json.load(res)
    return {k: obj.get(k) for k in ("done_reason", "response", "prompt_eval_count", "eval_count")}


def bounded_call(text, cap, timeout, available):
    # Bound the entire request, including a server that keeps sending bytes.
    result = subprocess.run([sys.executable, "-B", str(Path(__file__)), "--request"],
                            input=json.dumps([text, cap, timeout, available]), text=True,
                            capture_output=True, timeout=timeout, check=True)
    return json.loads(result.stdout)


def verify(facts, answer):
    if facts != DATA or answer != facts["summary"]["status"]:
        return None
    summary = facts["summary"]
    if answer != "plateau" or summary["stale"] < 3 or len(facts["trials"]) < 3:
        return None
    if max(facts["trials"]) >= summary["best_ap"]:
        return None
    return dict(reason=answer, best_epoch=summary["best_epoch"], best_ap=summary["best_ap"],
                max_trial_ap=max(facts["trials"]), source="A01/snapshot.json")


def run(state=None, limits=None, call=bounded_call, checkpoint=None):
    s = initial() if state is None else state
    limits = dict(LIMITS, **(limits or {}))
    start = time.monotonic()
    spent = s["elapsed"]

    def elapsed():
        return spent + time.monotonic() - start

    def stop(reason, status="partial"):
        s.update(status=status, reason=reason, elapsed=elapsed(), limits=limits)
        return s

    while True:
        if s["turns"] >= limits["turns"]:
            return stop("max_turns")
        text = prompt(s)
        # Conservative input reservation including Qwen template overhead.
        cap = min(96, limits["tokens"] - s["tokens"] - len(text.encode()) - 128)
        if cap < 1:
            return stop("token_budget")
        remaining = limits["seconds"] - elapsed()
        if remaining <= 0:
            return stop("deadline")
        s["turns"] += 1
        event = dict(turn=s["turns"], model=MODEL, cap=cap)
        s["events"].append(event)
        try:
            available = [a for a in DATA if a not in s["facts"]] or ["finish"]
            event["available"] = available
            reply = call(text, cap, remaining, available)
        except (TimeoutError, subprocess.TimeoutExpired):
            return stop("deadline")
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            event["error"] = type(exc).__name__
            return stop("api_error")
        counts = [reply.get(k) for k in ("prompt_eval_count", "eval_count")]
        if any(type(n) is not int or n < 0 for n in counts):
            return stop("missing_usage")
        s["tokens"] += sum(counts)
        reason = reply.get("done_reason")
        event.update(usage=counts, provider_stop=reason)
        if elapsed() >= limits["seconds"]:
            return stop("deadline")
        if s["tokens"] >= limits["tokens"]:
            return stop("token_budget")
        if reason != "stop":
            return stop({"length": "max_tokens", "max_tokens": "max_tokens",
                         "refusal": "refusal", "pause_turn": "pause_turn",
                         "stop_sequence": "stop_sequence"}.get(reason, "unknown_stop"))
        try:
            obj = json.loads(reply["response"])
            if (not isinstance(obj, dict) or set(obj) != {"action", "answer"} or
                    any(obj[k] not in spec["enum"] for k, spec in SCHEMA["properties"].items())):
                raise ValueError()
        except (ValueError, TypeError, KeyError):
            return stop("invalid_output")
        action = obj["action"]
        event.update(obj)
        if action == "finish":
            event["stop_reason"] = "end_turn"
            result = verify(s["facts"], obj["answer"])
            if result:
                s["result"] = result
                return stop("verified", "done")
            s["feedback"] = "Gate failed. Read both tools and report the exact status."
            event["gate"] = "failed"
            continue
        if obj["answer"] != "pending":
            return stop("invalid_arguments")
        event["stop_reason"] = "tool_use"
        recent = [e["action"] for e in s["events"][-3:]]
        if len(recent) == 3 and recent[0] == recent[2]:
            return stop("repeat" if recent[0] == recent[1] else "oscillation")
        event["tool_result"] = DATA[action]
        s["facts"][action] = DATA[action]
        s["feedback"] = "Read missing tool or finish. Do not repeat."
        s["elapsed"] = elapsed()
        if checkpoint and checkpoint(s):
            return stop("checkpoint", "paused")


if __name__ == "__main__":
    if sys.argv[1:] == ["--request"]:
        print(json.dumps(ollama(*json.load(sys.stdin))))
    else:
        for name, limits in [("limit", {"turns": 1}), ("success", {})]:
            state = run(limits=limits)
            print(name, state["reason"], state["turns"], state["tokens"])
            (HERE / (name + ".json")).write_text(json.dumps(state, indent=2) + "\n")
