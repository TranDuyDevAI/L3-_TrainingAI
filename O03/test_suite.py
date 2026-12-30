import json
import unittest
from unittest.mock import patch
from O01.controller import run
from O02.budget import Breakers, Budget, retry_delay
from O02.failures import DATA, simulate, scenarios
from O03.evaluate import HERE, CASES


class Suite(unittest.TestCase):
    def test_route_and_isolation(self):
        def backend(body, timeout):
            context = json.loads(body["prompt"].split("\n")[-1])
            self.assertEqual(set(context), {"status", "stale"})
            return dict(text='{"reason":"plateau"}', usage=[10, 7])
        r = run({"summary": DATA["summary"]}, "status", Budget(backend))
        self.assertEqual(r["status"], "verified")
        self.assertEqual(r["budget"]["steps"], 1)

    def test_no_recursion_or_invalid_input(self):
        for data, route in [(DATA, "run"), ({"trials": []}, "ranking"),
                            ({"trials": [True]}, "ranking"), ({}, "review")]:
            self.assertEqual(run(data, route, Budget(self.fail))["status"], "escalate")

    def test_shared_bounds(self):
        for key in ("seconds", "credits", "tokens", "steps", "fanout", "concurrency"):
            result = run(DATA, budget=Budget(self.fail, **{key: 0}))
            self.assertEqual(result["status"], "escalate")
            self.assertEqual(result["budget"]["steps"], 0)

    def test_recovery(self):
        cases = scenarios()
        self.assertEqual(cases["timeout_then_ok"]["status"], "verified")
        self.assertEqual(cases["timeout_then_ok"]["budget"]["retries"], 1)
        for name, code in [("permanent", "403"), ("retry_after_too_long", "retry_after_deadline"),
                           ("overloaded", "503"), ("open_circuit", "circuit_open"),
                           ("partial_budget", "steps_budget")]:
            row = cases[name]
            self.assertEqual(row["errors"]["trial_ranker"], code)
            self.assertEqual(row["status"], "partial")
            self.assertEqual(list(row["claims"]), ["stop_reader"])
        self.assertEqual(cases["open_circuit"]["budget"]["steps"], 1)

    def test_revision(self):
        fixed = simulate(["wrong"])
        self.assertEqual([r["rubric"]["score"] for r in fixed["rounds"]], [37.5, 100])
        stuck = simulate(["wrong", "wrong"])
        self.assertEqual(stuck["reason"], "no_improvement")
        self.assertEqual(len(stuck["rounds"]), 2)
        self.assertNotIn("trial_ranker", stuck["claims"])

    def test_half_open(self):
        breaker = Breakers()
        with patch("O02.budget.time.monotonic", return_value=1):
            breaker.record("x", True)
            breaker.record("x", True)
            self.assertEqual(breaker.state("x"), "open")
        with patch("O02.budget.time.monotonic", return_value=32):
            self.assertEqual(breaker.state("x"), "half-open")
            breaker.record("x", False)
            self.assertEqual(breaker.state("x"), "closed")

    def test_retry_policy(self):
        self.assertGreaterEqual(retry_delay("3", 0), 3)
        for code in (400, 401, 403, 404):
            self.assertEqual(simulate([code])["budget"]["retries"], 0)

    def test_live_gate(self):
        report = json.loads((HERE / "results.json").read_bytes())
        self.assertEqual(len(report["cases"]), len(CASES))
        scores = [0, 0]
        for row, (name, data, reason, trial) in zip(report["cases"], CASES):
            self.assertEqual((row["name"], row["data"]), (name, data))
            gold = dict(reason=reason, trial=trial)
            scores[0] += row["baseline"]["answer"] == gold
            multi = row["orchestrated"]
            answers = {k: v for c in multi["claims"].values() for k, v in c["answer"].items()}
            scores[1] += answers == gold and multi["status"] == "verified"
            for method in ("baseline", "orchestrated"):
                b = row[method]["budget"]
                for key in ("steps", "credits", "retries"):
                    self.assertLessEqual(b[key], b["limits"][key])
                self.assertLessEqual(b["charged_tokens"], b["limits"]["tokens"])
                self.assertLessEqual(b["elapsed_ms"], 1000*b["limits"]["seconds"])
        self.assertGreater(scores[1], scores[0])
