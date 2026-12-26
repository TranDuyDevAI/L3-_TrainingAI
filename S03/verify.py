"""Check recorded outcomes offline, replaying the validator on synthetic audits."""
import json
import subprocess
import sys
from combined import HERE, SKILL, CASES, encode

def load(name):
    return json.loads((HERE / name).read_text(encoding="utf8"))["rows"]

counts = [0, 0, 0]
for case, first, last in zip(CASES, load("combined.json"), load("results.json"), strict=True):
    key, question, audit, gold = case
    assert first["before"] == last["before"]
    for row in [first, last]:
        assert tuple(row[k] for k in ("id", "question", "audit", "expected")) == case
    raw = json.loads(first["before"]["raw"])
    assert encode(raw["action"], raw["issues"]) == first["before"]["result"]
    assert first["after"]["called"] == (json.loads(first["after"]["raw"])["action"] == "CALL")
    assert last["after"]["called"] == (last["after"]["selected"] == SKILL.name)
    for record in [first["after"], last["after"]]:
        if record["called"] and audit is not None:
            result = json.loads(subprocess.check_output([sys.executable, "-B", str(SKILL / "scripts/check.py")],
                                input=json.dumps(audit).encode(), timeout=15))
            assert result == record["checker"]
            assert encode(result["decision"], result["issues"]) == record["result"]
        elif record["called"]:
            assert record["result"] == "WAIT"
    for i, outcome in enumerate([first["before"], first["after"], last["after"]]):
        counts[i] += outcome["result"] == gold
    print(key, first["before"]["result"], first["after"]["result"], last["after"]["result"])
print("Correct:", counts, "out of", len(CASES))
