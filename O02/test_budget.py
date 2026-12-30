import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from O02.budget import Budget, classify, retry_delay
from O02.failures import simulate

SPEC = dict(task="read", context={}, output_schema={})


class RetryTests(unittest.TestCase):
    def test_classification(self):
        for error in (429, 500, 503, 529, "timeout", "connection"):
            self.assertEqual(classify(error), "transient")
        for error in (400, 401, 403, 404):
            self.assertEqual(classify(error), "permanent")

    @patch("O02.budget.time.sleep")
    def test_exhausted_before_retry(self, sleep):
        for cfg in (dict(steps=1), dict(tokens=300), dict(credits=350)):
            backend = Mock(side_effect=TimeoutError())
            budget = Budget(backend, **cfg)
            self.assertEqual(budget.call("single", SPEC)[1], next(iter(cfg)) + "_budget")
            self.assertEqual((backend.call_count, budget.retries), (1, 0))
        sleep.assert_not_called()

    @patch("O02.budget.time.sleep")
    def test_backoff_and_shared_cap(self, sleep):
        backend = Mock(side_effect=[dict(error=429, retry_after="2"),
                                    dict(text="{}", usage=[10, 1]), dict(error=503)])
        budget = Budget(backend, retries=99)
        self.assertEqual(budget.call("stop_reader", SPEC), ({}, None))
        self.assertEqual(budget.call("trial_ranker", SPEC), (None, "503"))
        sleep.assert_called_once_with(2)
        self.assertEqual((budget.retries, backend.call_count), (1, 3))
        self.assertEqual(backend.call_args_list[0].args[0], backend.call_args_list[1].args[0])

    def test_backoff_jitter(self):
        with patch("O02.budget.random.uniform", return_value=0.05):
            self.assertAlmostEqual(retry_delay(None, 0), 0.25)
            self.assertAlmostEqual(retry_delay(None, 1), 0.45)

    def test_deny_write(self):
        budget = Budget(self.fail)
        self.assertEqual(budget.call("delete_checkpoint", SPEC), (None, "operation_denied"))
        self.assertEqual(budget.events, [])

    def test_keeps_best_partial(self):
        result = simulate(["wrong"], steps=2)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["summary"], {"reason": "plateau"})
        self.assertEqual(result["errors"], {"trial_ranker": "steps_budget"})

    def test_logged_runs(self):
        runs = json.loads(Path(__file__).with_name("demo.json").read_bytes())["runs"]
        for key, reason in [("missing_model", "404"), ("one_step", "steps_budget")]:
            row = runs[key]
            self.assertEqual(row["errors"]["trial_ranker"], reason)
            self.assertEqual(row["status"], "partial")
            self.assertEqual(row["summary"], {"reason": "plateau"})
            self.assertEqual(row["budget"]["retries"], 0)
        recovered = runs["injected_timeout"]
        self.assertEqual(recovered["status"], "verified")
        self.assertEqual(recovered["summary"], {"reason": "plateau", "trial": 3})
        self.assertEqual(recovered["budget"]["retries"], 1)
        first, failed, second = recovered["budget"]["events"]
        self.assertEqual([e["attempt"] for e in (first, failed, second)], [1, 1, 2])
        self.assertTrue(0.2 <= failed["wait_seconds"] <= 0.3)
