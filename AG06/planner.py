"""Bounded AUTO_320 investigation. Python 3.10+."""
import json
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Literal

HERE = Path(__file__).resolve().parent
PRIMARY = "A01/snapshot.json"
BACKUP = "A02/checkpoint.json"


@dataclass(frozen=True)
class Step:
    name: Literal["summary", "trials", "compare"]
    source: str
    done_when: Literal["valid_summary", "valid_aps", "matches_evidence"]


@dataclass(frozen=True)
class Plan:
    goal: str
    steps: tuple[Step, ...]
    revision: int = 0


PLAN = Plan("Compare AUTO_320 trials to incumbent", (
    Step("summary", PRIMARY, "valid_summary"),
    Step("trials", PRIMARY, "valid_aps"),
    Step("compare", "facts", "matches_evidence")))


def read(source):
    data = json.loads((HERE.parent / source).read_bytes())
    return data["source"] if source == BACKUP else data


def ap(x):
    return type(x) in (float, int) and 0 <= x <= 1


def check(rule, value, facts):
    if rule == "valid_summary":
        return (isinstance(value, dict) and ap(value.get("best_ap"))
                and value.get("status") in ("plateau", "budget", "failed"))
    if rule == "valid_aps":
        return isinstance(value, list) and bool(value) and all(map(ap, value))
    if rule == "matches_evidence":
        return (type(value) is bool and
                value == any(x > facts["summary"]["best_ap"] for x in facts["trials"]))
    raise ValueError("unknown condition")


def run(load=read):
    plan = PLAN
    facts, events = {}, []
    plans = [asdict(plan)]
    result = dict(plans=plans, events=events, facts=facts, status="review")
    while len(facts) < len(plan.steps):
        i = len(facts)
        step = plan.steps[i]
        try:
            if step.name == "compare":
                value = max(facts["trials"]) > facts["summary"]["best_ap"]
            else:
                data = load(step.source)
                value = data[step.name]
                if any(data[k] != v for k, v in facts.items()):
                    raise ValueError("inconsistent sources")
            error = None if check(step.done_when, value, facts) else step.done_when
        except (KeyError, TypeError, ValueError, OSError) as exc:
            error = type(exc).__name__
        events.append(dict(step=step.name, revision=plan.revision, error=error))
        if not error:
            facts[step.name] = value
        elif plan.revision or step.source != PRIMARY:
            return result
        else:
            remaining = tuple(replace(s, source=BACKUP) if s.source == PRIMARY else s
                              for s in plan.steps[i:])
            plan = replace(plan, steps=plan.steps[:i] + remaining, revision=1)
            plans.append(asdict(plan))
    return dict(result, status="done")


def missing_trials(source):
    return dict(read(source), trials=[]) if source == PRIMARY else read(source)


if __name__ == "__main__":
    cases = dict(normal=run(), injected_missing_trials=run(missing_trials), unavailable=run(lambda _: {}))
    (HERE / "plans.json").write_text(json.dumps(cases, indent=2) + "\n")
    print([r["status"] for r in cases.values()])
