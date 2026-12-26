"""Compare the same saved baseline to the S04 selector and the actual checker."""
import json
import subprocess
import sys

import yaml
from combined import CASES, HERE, MODEL, SKILL, encode

sys.path.insert(0, str(HERE.parent / "S04"))
from evaluate import choose


def main():
    meta = yaml.safe_load((SKILL / "SKILL.md").read_text(encoding="utf8").split("---", 2)[1])
    rows = []
    baseline = json.loads((HERE / "combined.json").read_text(encoding="utf8"))["rows"]
    for (key, question, audit, gold), old in zip(CASES, baseline, strict=True):
        if (key, question, audit, gold) != tuple(old[k] for k in ("id", "question", "audit", "expected")):
            raise ValueError("Cases changed")
        before = old["before"]
        selected = choose(meta["name"], meta["description"], question)
        after = dict(selected=selected, called=selected == SKILL.name, result="SKIP")
        if after["called"]:
            if audit is None:
                after["result"] = "WAIT"
            else:
                raw = subprocess.check_output([sys.executable, "-B", str(SKILL / "scripts/check.py")],
                                              input=json.dumps(audit).encode(), timeout=15)
                out = json.loads(raw)
                after.update(checker=out, result=encode(out["decision"], out["issues"]))
        rows.append(dict(id=key, question=question, audit=audit, expected=gold, before=before, after=after))
        print(key, gold, before["result"], after["called"], after["result"], flush=True)
    (HERE / "results.json").write_text(json.dumps(dict(model=MODEL, description=meta["description"], rows=rows),
                               ensure_ascii=False, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
