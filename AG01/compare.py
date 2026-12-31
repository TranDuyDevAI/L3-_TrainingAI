"""Regrade recorded A03 trials against a fixed-order reader."""
import json
from pathlib import Path
from A01 import loop
from A03.evaluate import grade

HERE = Path(__file__).resolve().parent


def fixed(task):
    actions = iter(["summary", "trials", "finish"])

    def choose(*args):
        action = next(actions)
        answer = loop.DATA["summary"]["status"] if action == "finish" else "pending"
        return dict(response=json.dumps(dict(action=action, answer=answer)),
                    done_reason="stop", prompt_eval_count=0, eval_count=0)

    return loop.run(call=choose, limits=task.get("limits"))


def compare():
    root = HERE.parent / "A03"
    runs = json.loads((root / "runs.json").read_bytes())
    tasks = json.loads((root / "tasks.json").read_bytes())
    rows = []
    for task in tasks:
        if "fault" in task:
            continue
        states = [r["state"] for r in runs[task["id"]]]
        baseline = fixed(task)
        def passed(state):
            return all(grade(task, state).values())
        rows.append(dict(task=task["id"], fixed=passed(baseline),
                         recorded_agent=[passed(s) for s in states],
                         first_actions=[s["events"][0]["action"] for s in states]))
    return rows


if __name__ == "__main__":
    rows = compare()
    print(rows)
    (HERE / "comparison.json").write_text(json.dumps(rows, indent=2) + "\n")
