"""S06 offline exercise. The fixture provider acts as the engineer, outside the skill."""
import json
import subprocess
import sys
from pathlib import Path

CHECK = Path(__file__).resolve().parents[1] / ".agents/skills/xray-preflight/scripts/check.py"


def audit(width):
    splits = [{"A", "B"}, {"C"}, {"D"}]
    shared = {pid for group in splits for pid in group
              if sum(pid in other for other in splits) > 1}
    return dict(pretrained=False, patient_overlap=len(shared), num_outputs=width)


def review(widths, log=print):
    previous = None
    source = iter(widths)
    for attempt in range(1, 4):
        width = next(source, None)
        if width is None:
            log("STOP: no fresh audit")
            return "BLOCK" if previous else "WAIT"
        current = audit(width)
        if current == previous:
            log("STOP: unchanged audit")
            return "BLOCK"
        if previous:
            log(f"Fixture engineer changed classifier width: {previous['num_outputs']} -> {width}")
        log(f"Check {attempt}/3: {json.dumps(current)}")
        proc = subprocess.run([sys.executable, "-B", str(CHECK)], input=json.dumps(current),
                              text=True, capture_output=True, timeout=15)
        log(f"check.py exit={proc.returncode} stdout={proc.stdout.strip()}")
        if proc.returncode:
            raise RuntimeError("Checker failed")
        result = json.loads(proc.stdout)
        if result == {"decision": "READY", "issues": []}:
            log("STOP: READY. No training launched.")
            return "READY"
        if result != {"decision": "BLOCK", "issues": ["HEAD"]}:
            raise ValueError("Unexpected result for this HEAD-only fixture")
        if attempt == 3:
            log("STOP: BLOCK. Two revisions exhausted. Escalate HEAD to engineer.")
            return "BLOCK"
        log("Feedback: HEAD. Compare classifier width with 14 labels and regenerate audit.")
        previous = current


if __name__ == "__main__":
    for widths, expected in [([12, 14], "READY"), ([12, 13, 15, 14], "BLOCK")]:
        print("Synthetic review. Available widths:", widths)
        if review(widths) != expected:
            raise AssertionError("Unexpected final status")
    for widths, expected in [([], "WAIT"), ([14], "READY"), ([12], "BLOCK"),
                             ([12, 12, 14], "BLOCK"), ([12, 13, 14], "READY")]:
        if review(widths, lambda _: None) != expected:
            raise AssertionError(widths)
    print("PASS: 7 scenarios")
