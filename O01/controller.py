"""Route a known query or coordinate a composite AUTO_320 review."""
import math
import re
import unicodedata
from A07.delegate import split
from O02.budget import Budget
from O03.grader import check, grade, aggregate, MAX_ROUNDS, THRESHOLD

MAX_WORKERS = 2
ROUTES = {"status": ["stop_reader"], "ranking": ["trial_ranker"],
          "review": ["stop_reader", "trial_ranker"]}


def plan_for(route, data):
    if route not in ROUTES:
        raise ValueError("unknown_route")
    jobs = ROUTES[route]
    if not 1 <= len(jobs) <= MAX_WORKERS or len(set(jobs)) != len(jobs):
        raise ValueError("capacity")
    summary = data.get("summary", {})
    trials = data.get("trials")
    if "stop_reader" in jobs and (summary.get("status") not in ("budget", "failed", "plateau")
                                  or type(summary.get("stale")) is not int or summary["stale"] < 0):
        raise ValueError("invalid_summary")
    if "trial_ranker" in jobs and (not isinstance(trials, list) or not 1 <= len(trials) <= 100
            or any(type(x) not in (int, float) or not math.isfinite(x) or not 0 <= x <= 1 for x in trials)):
        raise ValueError("invalid_trials")
    scoped = dict(summary=summary if "stop_reader" in jobs else dict(status="", stale=0),
                  trials=trials if "trial_ranker" in jobs else [0])
    specs = split(scoped)
    specs["stop_reader"]["task"] = "Copy the exact value of status into reason. Ignore stale."
    if not set(jobs) <= specs.keys():
        raise ValueError("unknown_worker")
    return {key: specs[key] for key in jobs}


def run(data, route="review", budget=None, *, raw_first_rank=False):
    budget = budget or Budget()
    claims, rounds, errors = {}, [], {}
    try:
        plan = plan_for(route, data)
        if (type(budget.cfg["fanout"]) is not int
                or not 1 <= len(plan) <= min(MAX_WORKERS, budget.cfg["fanout"])
                or budget.cfg["concurrency"] != 1):
            raise ValueError("capacity")
    except (ValueError, AttributeError, TypeError) as exc:
        return dict(status="escalate", reason=str(exc), claims={}, budget=budget.report())
    assignments = []
    pending = dict(plan)
    if raw_first_rank and "trial_ranker" in pending:
        # O03 demonstration: reproduce the original A07 raw-AP prompt for round one.
        pending["trial_ranker"] = dict(plan["trial_ranker"],
            task="Return the 1-based index of the largest AP. First wins ties.",
            context={"trial_ap": data["trials"]})
    previous = -1
    for number in range(1, MAX_ROUNDS + 1):
        feedback, replies = {}, {}
        for name, spec in list(pending.items()):
            assignments.append(dict(round=number, worker=name, task=spec["task"],
                                    inputs=list(spec["context"]), output=spec["output_schema"]["required"]))
            value, error = budget.call(name, spec)
            if error:
                errors[name] = error
                del pending[name]
                continue
            claim, problem = check(name, value, data)
            # Record only bounded schema fields, never arbitrary model text.
            key = spec["output_schema"]["required"][0]
            valid = (type(value) is dict and set(value) == {key}
                     and type(value[key]) in (int, str)
                     and value[key] in spec["output_schema"]["properties"][key]["enum"])
            replies[name] = dict(output=value if valid else None, accepted=claim is not None)
            if problem:
                if name == "stop_reader":
                    problem = "Read only this status field and copy its value unchanged into reason."
                feedback[name] = problem
                pending[name] = dict(plan[name], task=plan[name]["task"] + " " + problem)
                if name == "stop_reader":
                    pending[name]["context"] = {"status": data["summary"]["status"]}
            else:
                claims[name] = claim
                del pending[name]
        rubric = grade(plan, claims)
        rounds.append(dict(round=number, replies=replies, summary=aggregate(claims),
                           rubric=rubric, feedback=feedback))
        if rubric["score"] >= THRESHOLD:
            reason = "accepted"
            break
        if not pending:
            reason = "worker_failure"
            break
        if rubric["score"] <= previous:
            reason = "no_improvement"
            break
        previous = rubric["score"]
    else:
        reason = "round_limit"
    status = "verified" if reason == "accepted" else ("partial" if claims else "escalate")
    summary = aggregate(claims)
    return dict(status=status, reason=reason, plan=list(plan), claims=claims,
                assignments=assignments, summary=summary,
                errors=errors, rounds=rounds, budget=budget.report())


def classify_query(query):
    """Conservative natural-language routing; unclear and mutating requests escalate."""
    if not isinstance(query, str) or not query.strip() or len(query) > 300:
        return "unknown"
    q = "".join(c for c in unicodedata.normalize("NFD", query.casefold()) if not unicodedata.combining(c))
    q = q.replace("đ", "d")
    if re.search(r"\b(delete|restart|resume|modify|xoa|khoi dong|chay lai|sua|hay doi)\b", q):
        return "unknown"
    status = bool(re.search(r"\b(status|stopped|stop|plateau|trang thai|dung|ket thuc)\b", q))
    ranking = bool(re.search(r"\b(best|rank|ranking|highest|macro ap|tot nhat|cao nhat|xep hang)\b", q))
    if status and ranking:
        return "review" if re.search(r"\b(and|va|cung)\b", q) else "unknown"
    return "status" if status else "ranking" if ranking else "unknown"


def run_query(data, query, budget=None):
    route = classify_query(query)
    result = run(data, route, budget)
    result["route"] = route
    result["failed_subtasks"] = sorted(set(result.get("plan", [])) - set(result.get("claims", {})))
    return result
