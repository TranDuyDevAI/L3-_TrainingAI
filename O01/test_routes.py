import json
import unittest
from pathlib import Path
from unittest.mock import patch

from O01.controller import MAX_WORKERS, ROUTES, run
from O02.budget import Budget
from O02.failures import DATA, simulate


class RoutingTests(unittest.TestCase):
    def test_third_worker_blocked_even_with_high_budget(self):
        self.assertEqual(MAX_WORKERS, 2)
        with patch.dict(ROUTES, review=["stop_reader", "trial_ranker", "extra"]):
            row = run(DATA, budget=Budget(self.fail, fanout=99))
        self.assertEqual((row["status"], row["reason"]), ("escalate", "capacity"))
        self.assertEqual(row["budget"]["steps"], 0)

    def test_lower_limit_and_serial_only(self):
        for cfg in (dict(fanout=1), dict(concurrency=2)):
            row = run(DATA, budget=Budget(self.fail, **cfg))
            self.assertEqual(row["reason"], "capacity")
            self.assertEqual(row["budget"]["steps"], 0)

    def test_unknown_worker(self):
        with patch.dict(ROUTES, review=["extra"]):
            row = run(DATA, budget=Budget(self.fail))
        self.assertEqual(row["reason"], "unknown_worker")

    def test_partial_keeps_only_verified_evidence(self):
        row = simulate([403])
        self.assertEqual(row["status"], "partial")
        self.assertEqual(row["summary"], {"reason": "plateau"})
        self.assertNotIn("trial_ranker", row["claims"])

    def test_real_sequence(self):
        rows = json.loads(Path(__file__).with_name("routes.json").read_bytes())
        self.assertEqual(list(rows), ["status", "ranking", "unknown", "review"])
        self.assertEqual([r["step"] for r in rows.values()], [1, 2, 3, 4])
        times = [row["started_utc"] for row in rows.values()]
        self.assertEqual(times, sorted(times))
        self.assertEqual(len({row["trace_id"] for row in rows.values()}), 4)
        self.assertEqual(rows["unknown"]["budget"]["steps"], 0)
        self.assertEqual(rows["unknown"]["status"], "escalate")
        for key in ("status", "ranking", "review"):
            row = rows[key]
            self.assertEqual(row["status"], "verified")
            self.assertEqual(row["plan"], ROUTES[key])
            for field in ("assignments", "claims"):
                workers = list(row[field]) if field == "claims" else [a["worker"] for a in row[field]]
                self.assertEqual(set(workers), set(ROUTES[key]))
            events = row["budget"]["events"]
            self.assertEqual({e["worker"] for e in events}, set(ROUTES[key]))
            self.assertEqual(sum(sum(e["usage"]) for e in events), row["budget"]["charged_tokens"])
        summary = rows["review"]["summary"]
        self.assertEqual(summary, rows["status"]["summary"] | rows["ranking"]["summary"])
        self.assertEqual(summary["reason"], DATA["summary"]["status"])
        self.assertEqual(summary["trial"], DATA["trials"].index(max(DATA["trials"])) + 1)
