"""Validate a single bounded audit from stdin. No paths or command arguments."""
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "G1"))
from guard import checked, policy, unique_object

MAX_BYTES = 4096


def reject_constant(_):
    raise ValueError("nonstandard JSON")


def finite_float(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("non-finite number")
    return value


def main():
    if len(sys.argv) != 1:
        sys.exit("Expected JSON on stdin only")
    raw = sys.stdin.buffer.read(MAX_BYTES + 1)
    try:
        if len(raw) > MAX_BYTES:
            raise ValueError("oversized input")
        audit = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                           parse_constant=reject_constant, parse_float=finite_float)
        decision = policy(audit)
    except (ValueError, RecursionError):
        print("Invalid audit: expected one UTF-8 JSON object up to 4096 bytes", file=sys.stderr)
        return 2
    print(json.dumps(checked(json.dumps(decision), audit)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
