"""Local three-tier loading demo, using the existing S04 selector."""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from loader import DOC, ROOT, SKILL, discover, instructions

sys.path.insert(0, str(ROOT))
from S04.evaluate import choose

CASES = [
    ("Explain pretrained weights versus training from scratch.", None, "SKIP"),
    ("Kiểm tra cấu hình XRayAI này trước khi train, có chạy được không?", None, "WAIT"),
    ("Can this XRayAI training run proceed? Check for patient leakage.",
     dict(pretrained=False, patient_overlap=2, num_outputs=14), "BLOCK"),
    ("Kiểm tra số đầu ra của cấu hình XRayAI này trước khi chạy.",
     dict(pretrained=False, patient_overlap=0, num_outputs=14), "READY"),
]


def run(task, audit, selector=choose):
    meta, offset = discover()
    events = [dict(tier=1, file=DOC.relative_to(ROOT).as_posix(), bytes_read=offset,
                   fields=["name", "description"])]
    selected = selector(meta["name"], meta["description"], task)
    trace = dict(task=task, audit=audit, selected=selected, events=events)
    if selected == "no_match":
        return dict(trace, decision="SKIP")
    if selected != SKILL.name:
        raise ValueError("Unregistered skill")
    body = instructions(offset)
    events.append(dict(tier=2, start_byte=offset, bytes_read=len(body.encode())))
    script = ".agents/skills/xray-preflight/scripts/check.py"
    if script not in body or "If absent, ask for it and pause" not in body:
        raise ValueError("Review workflow changed")
    if audit is None:
        return dict(trace, decision="WAIT")
    data = json.dumps(audit).encode()
    if len(data) > 4096:
        raise ValueError("Oversize audit")
    proc = subprocess.run([sys.executable, "-B", script], cwd=ROOT, input=data,
                          capture_output=True, check=True, timeout=15)
    result = json.loads(proc.stdout)
    if result["decision"] not in ("READY", "BLOCK") or not isinstance(result["issues"], list):
        raise ValueError("Unexpected checker response")
    events.append(dict(tier=3, script=script, exit_code=proc.returncode, output=result))
    return dict(trace, decision=result["decision"])


if __name__ == "__main__":
    traces = []
    for task, audit, expected in CASES:
        case = run(task, audit)
        print(case["selected"], case["decision"], [e["tier"] for e in case["events"]])
        if case["decision"] != expected:
            raise ValueError(case)
        if audit is not None and case["events"][-1]["output"]["issues"] != (["SPLIT"] if audit["patient_overlap"] else []):
            raise ValueError("Unexpected issues")
        traces.append(case)
    # Measure the entire document separately, after all routing decisions.
    doc = DOC.read_text(encoding="utf8")
    report = dict(time=datetime.now(timezone.utc).isoformat(), model="qwen3:4b",
                  lines=len(doc.splitlines()), words=len(doc.split()), traces=traces)
    Path(__file__).with_name("trace.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
