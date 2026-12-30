"""Offline decision checks for the A07 delegation workflow."""

import unittest

from A07.delegate import run


def evaluate(trials, best_ap, *, trial=2, reason="plateau"):
    data = {
        "summary": {"status": "plateau", "stale": 3, "best_ap": best_ap},
        "trials": trials,
    }

    def simulated_call(spec):
        answers = {"reason": reason, "trial": trial}
        key, = spec["output_schema"]["required"]
        return {key: answers[key]}

    return run(data, call=simulated_call)["verified_result"]


class DecisionTests(unittest.TestCase):
    def test_improved_peak_requires_review(self):
        result = evaluate([0.6, 0.8, 0.7], 0.75)
        self.assertEqual(result, {
            "reason": "plateau",
            "best_trial": 2,
            "trial_ap": 0.8,
            "best_ap": 0.75,
            "decision": "review_candidate",
        })

    def test_equal_peak_retains_incumbent(self):
        result = evaluate([0.6, 0.8], 0.8)
        self.assertEqual(result["decision"], "retain_incumbent")

    def test_lower_peak_retains_incumbent(self):
        result = evaluate([0.6, 0.8], 0.9)
        self.assertEqual(result["decision"], "retain_incumbent")

    def test_wrong_stop_reason_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "contradicts source"):
            evaluate([0.6, 0.8], 0.75, reason="budget")

    def test_first_trial_wins_exact_tie(self):
        trials = [0.6, 0.8, 0.8]
        self.assertEqual(evaluate(trials, 0.75)["best_trial"], 2)
        with self.assertRaisesRegex(ValueError, "contradicts source"):
            evaluate(trials, 0.75, trial=3)

    def test_rounded_tie_cannot_override_raw_peak(self):
        # Both scores become 80000 for the ranker. The join checks raw AP.
        trials = [0.800001, 0.800002]
        with self.assertRaisesRegex(ValueError, "contradicts source"):
            evaluate(trials, 0.8, trial=1)
        self.assertEqual(evaluate(trials, 0.8)["trial_ap"], trials[1])
