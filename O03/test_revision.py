import json
import unittest
from pathlib import Path

from O01.controller import run
from O02.budget import Budget
from O02.failures import DATA
from O03.grader import MAX_ROUNDS, THRESHOLD, check


def scripted(*answers):
    replies = iter(answers)

    def backend(body, timeout):
        return dict(text=json.dumps(next(replies)), usage=[1, 1])

    return run(DATA, budget=Budget(backend))


class RevisionTests(unittest.TestCase):
    def test_live_trace(self):
        log = json.loads(Path(__file__).with_name("revision.json").read_bytes())
        result = log["result"]
        self.assertEqual(result["status"], "verified")
        self.assertEqual(len(log["requests"]), result["budget"]["steps"])
        self.assertEqual(log["max_rounds"], MAX_ROUNDS)
        self.assertEqual(log["threshold"], THRESHOLD)
        accepted = {}
        for row in result["rounds"]:
            for name, reply in row["replies"].items():
                self.assertNotIn(name, accepted)
                claim, _ = check(name, reply["output"], DATA)
                self.assertEqual(reply["accepted"], claim is not None)
                if claim:
                    accepted[name] = claim
            merged = {k: v for c in accepted.values() for k, v in c["answer"].items()}
            self.assertEqual(row["summary"], merged)
        self.assertEqual(result["claims"], accepted)
        self.assertEqual(result["summary"], merged)

    def test_only_rejected_worker_revises(self):
        r = scripted({"reason": "plateau"}, {"trial": 1}, {"trial": 3})
        first, last = r["rounds"]
        self.assertEqual(first["summary"], {"reason": "plateau"})
        self.assertEqual(set(last["replies"]), {"trial_ranker"})
        self.assertEqual([s["rubric"]["score"] for s in r["rounds"]], [37.5, 100])

    def test_hard_ceiling(self):
        r = scripted({"reason": "failed"}, {"trial": 1}, {"reason": "plateau"},
                     {"trial": 1}, {"trial": 1})
        self.assertEqual(len(r["rounds"]), 3)
        self.assertEqual(r["budget"]["steps"], 5)
        self.assertEqual(r["status"], "partial")
        self.assertEqual(r["summary"], {"reason": "plateau"})

    def test_stagnation(self):
        r = scripted({"reason": "plateau"}, {"trial": 1}, {"trial": 1})
        self.assertEqual(r["reason"], "no_improvement")
        self.assertEqual(len(r["rounds"]), 2)

    def test_unsupported_fields(self):
        bad = {"trial": 3, "extra": "untrusted"}
        r = scripted({"reason": "plateau"}, bad, bad)
        self.assertNotIn("untrusted", json.dumps(r))
        self.assertNotIn("trial", r["summary"])
        self.assertIsNone(check("unknown", {"trial": 3}, DATA)[0])
