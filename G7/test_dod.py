import subprocess
import unittest
from unittest.mock import patch
from W02.evaluate import bounded_classify, execute
from W04.operations import summarize


class DoD(unittest.TestCase):
    @patch("W02.evaluate.subprocess.run", side_effect=subprocess.TimeoutExpired("branch", 1))
    def test_branch_deadline(self, mock):
        vote = bounded_classify("CUDA","qwen3:4b",1)
        self.assertEqual(vote["error"],"branch_timeout")
        self.assertEqual(mock.call_args.kwargs["timeout"],1)

    @patch("W02.evaluate.bounded_classify")
    def test_reconcile(self, call):
        call.side_effect = lambda text, model: dict(label="MEMORY" if model.startswith("qwen") else "LABEL", evidence_verified=True, tokens=10)
        self.assertEqual(execute("CUDA failure")["result"]["route"],"ESCALATE")
        self.assertEqual(call.call_count,2)

    def test_cost_reporting(self):
        stats = summarize([dict(status="done",ms=100,tokens=20,votes=[{}]),
                           dict(status="dead_letter",ms=300,tokens=0,votes=[{"error":"branch_timeout"}])])
        self.assertEqual(stats["measured_tokens"],20)
        self.assertEqual(stats["usage_unknown_runs"],1)
        self.assertEqual(stats["p95_ms"],300)
        self.assertIsNone(stats["currency_cost"])
