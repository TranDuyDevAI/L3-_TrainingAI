"""Independent deterministic evaluator against raw observations."""
def check(name, answer, data):
    if name == "stop_reader":
        key, expected, path = "reason", data["summary"]["status"], "/summary/status"
    else:
        key = "trial"
        expected = max(range(len(data["trials"])), key=data["trials"].__getitem__) + 1
        path = f"/trials/{expected - 1}"
    if type(answer) is not dict or set(answer) != {key} or type(answer[key]) != type(expected):
        return None, "Return exactly the requested field and type."
    if answer[key] != expected:
        return None, "Recheck the logged status or compare all scores, first wins ties."
    return dict(worker=name, answer=answer, evidence=path), None


def grade(plan, claims):
    fraction = len(claims) / len(plan)
    # Only independently checked answers enter claims.
    accuracy = 60 * fraction
    coverage = 25 if set(plan) == set(claims) else 0
    evidence = 15 * sum(bool(c.get("evidence")) for c in claims.values()) / len(plan)
    return dict(accuracy=accuracy, coverage=coverage, evidence=evidence,
                score=accuracy + coverage + evidence)
