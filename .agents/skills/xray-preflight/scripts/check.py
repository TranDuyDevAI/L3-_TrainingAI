"""Check one trusted training audit from standard input."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "G1"))
from guard import checked, policy, unique_object

if __name__ == "__main__":
    audit = json.load(sys.stdin, object_pairs_hook=unique_object)
    result = checked(json.dumps(policy(audit)), audit)
    print(json.dumps(result))
