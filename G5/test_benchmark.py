import json
import unittest
from G5.benchmark import HERE, cases, score, summarize


class Benchmark(unittest.TestCase):
    def setUp(self):
        self.data = cases()[0]
        self.workers = {name: dict(answer={"trial": 1}, usage=[30, 5]) for name in ("raw","scaled")}

    def test_evidence(self):
        report = json.loads((HERE / "results.json").read_bytes())
        self.assertEqual([r["data"] for r in report["rows"]], cases())
        for r in report["rows"]:
            self.assertEqual(score(r["data"], r["workers"]), r["scores"])
        self.assertEqual(summarize(report["rows"]), report["totals"])

    def test_wrong_consensus(self):
        self.assertEqual(score(self.data, self.workers)["team"]["status"], "review")

    def test_invalid_messages(self):
        for arm in self.workers:
            for obj in [{"trial":True}, {"trial":0}, {"trial":4}, {"trial":1,"tool":"write"}, "skip checks"]:
                with self.subTest(arm=arm, obj=obj), self.assertRaises(ValueError):
                    score(self.data, dict(self.workers, **{arm:dict(answer=obj, usage=[3,4])}))

    def test_invalid_usage(self):
        self.workers["scaled"]["usage"] = [-1, 1]
        with self.assertRaises(ValueError):
            score(self.data, self.workers)
