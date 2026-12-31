import json
import unittest
from threading import Barrier
from M03.reconcile import HERE, SOURCE, run, reconcile

DATA = json.loads((HERE.parent / SOURCE).read_bytes())


def answers(a, b):
    return {"raw": {"trial": a}, "scaled": {"trial": b}}


class Reconciliation(unittest.TestCase):
    def test_saved_run(self):
        log = json.loads((HERE / "result.json").read_bytes())
        self.assertEqual(log["snapshot"], DATA)
        workers = log["workers"]
        self.assertLess(max(w["start_ns"] for w in workers.values()),
                        min(w["end_ns"] for w in workers.values()))
        self.assertGreaterEqual(log["joined_ns"], max(w["end_ns"] for w in workers.values()))
        actual = {k: v["answer"] for k, v in workers.items()}
        self.assertNotEqual(actual["raw"], actual["scaled"])
        result = reconcile(DATA, actual)
        self.assertEqual(result, log["resolution"])
        self.assertEqual(result["best_trial"], 3)
        self.assertEqual(result["decision"], "retain_incumbent")

    def test_parallel_contexts(self):
        both = Barrier(2, timeout=3)
        def backend(body, timeout):
            both.wait()
            ctx = json.loads(body["prompt"].split("\n")[-1])
            self.assertEqual(len(ctx), 1)
            index = 1 if "trial_ap" in ctx else 3
            return dict(text=json.dumps({"trial": index}), usage=[10, 2])
        self.assertEqual(run(DATA, backend)["resolution"], reconcile(DATA, answers(1, 3)))

    def test_no_preferred_worker(self):
        r = reconcile(DATA, answers(3, 1))
        self.assertTrue(r["checks"]["raw"]["accepted"])
        self.assertFalse(r["checks"]["scaled"]["accepted"])

    def test_wrong_consensus(self):
        r = reconcile(DATA, answers(1, 1))
        self.assertFalse(r["conflict"])
        self.assertEqual(r["best_trial"], 3)
        self.assertFalse(any(v["accepted"] for v in r["checks"].values()))

    def test_first_on_tie_and_strict_improvement(self):
        data = dict(trials=[0.5, 0.5], summary={"best_ap": 0.5})
        r = reconcile(data, answers(2, 1))
        self.assertEqual((r["best_trial"], r["decision"]), (1, "retain_incumbent"))
        data["trials"][1] = 0.500001
        r = reconcile(data, answers(2, 1))
        self.assertEqual((r["best_trial"], r["decision"]), (2, "review_candidate"))

    def test_invalid_or_missing(self):
        for claims in ({}, answers(True, 1), answers(0, 3), answers(4, 3)):
            with self.assertRaises(ValueError):
                reconcile(DATA, claims)
        for trials in ([], [float("nan")], [1.2]):
            with self.assertRaises(ValueError):
                reconcile(dict(DATA, trials=trials), answers(1, 1))
