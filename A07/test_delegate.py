import json
import unittest
from threading import Barrier
from delegate import HERE, SOURCE, run, split

DATA = json.loads((HERE.parent / SOURCE).read_bytes())
LOG = json.loads((HERE / "delegation.json").read_bytes())


def answer(spec):
    key = "stop_reader" if "status" in spec["context"] else "trial_ranker"
    return LOG["children"][key]["answer"]


class Delegation(unittest.TestCase):
    def test_isolated(self):
        jobs = split(DATA)
        self.assertEqual(set(jobs["stop_reader"]["context"]), {"status", "stale"})
        self.assertEqual(set(jobs["trial_ranker"]["context"]), {"ap_per_100000"})
        for name, spec in jobs.items():
            self.assertEqual(LOG["children"][name]["assignment"], spec)

    def test_parallel_and_join(self):
        barrier = Barrier(2, timeout=3)
        def both(spec):
            barrier.wait()
            return answer(spec)
        result = run(DATA, both)
        self.assertEqual(result["verified_result"], LOG["verified_result"])
        for log in (result, LOG):
            children = log["children"].values()
            self.assertLess(max(c["start_ns"] for c in children), min(c["end_ns"] for c in children))
            self.assertGreaterEqual(log["join_ns"], max(c["end_ns"] for c in children))

    def test_wrong_rank(self):
        for index in [1, 2]:
            with self.assertRaisesRegex(ValueError, "contradicts"):
                run(DATA, lambda s: answer(s) if "status" in s["context"] else {"trial": index})

    def test_bad_schema(self):
        for invalid in ({"trial": True}, {"trial": 0}, {"trial": 3, "extra": 1}):
            with self.assertRaisesRegex(ValueError, "Invalid"):
                run(DATA, lambda s: answer(s) if "status" in s["context"] else invalid)

    def test_no_partial_decision(self):
        def fail(spec):
            if "status" in spec["context"]:
                raise TimeoutError()
            return answer(spec)
        with self.assertRaises(TimeoutError):
            run(DATA, fail)
