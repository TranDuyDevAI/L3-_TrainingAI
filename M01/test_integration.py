"""Apply the ranker's actual instructions instead of supplying a known answer."""
import unittest
from A07.delegate import run


def follow_prompt(spec):
    ctx = spec["context"]
    if "status" in ctx:
        return {"reason": ctx["status"]}
    rows = next(iter(ctx.values()))
    return {"trial": max(rows, key=lambda row: row["score"])["trial"]}


class Integration(unittest.TestCase):
    def test_distinct_peaks_and_exact_ties(self):
        for trials, expected in [([0.500001, 0.500002], 2), ([0.5, 0.5], 1),
                                 ([0.500002, 0.500001, 0.500002], 1)]:
            with self.subTest(trials=trials):
                data = dict(summary=dict(status="plateau", stale=3, best_ap=0.5),
                            trials=trials)
                result = run(data, follow_prompt)["verified_result"]
                self.assertEqual(result["best_trial"], expected)
