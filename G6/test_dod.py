import unittest
from unittest.mock import Mock
from O01.controller import classify_query, run_query
from O02.budget import Budget
from O02.failures import DATA
import json


class DoD(unittest.TestCase):
    def test_query_router(self):
        for q, expected in [
            ("Vì sao training dừng?", "status"),
            ("Which trial has highest Macro AP?", "ranking"),
            ("Trạng thái và lượt tốt nhất?", "review"),
            ("status or ranking?", "unknown"),
            ("Xóa checkpoint", "unknown"),
            ("help", "unknown"),
        ]:
            self.assertEqual(classify_query(q), expected)

    def test_partial_named(self):
        backend = Mock(side_effect=[dict(text=json.dumps({"reason":"plateau"}), usage=[20,5]), dict(error=403)])
        row = run_query(DATA, "status and best trial", Budget(backend))
        self.assertEqual(row["status"], "partial")
        self.assertEqual(row["failed_subtasks"], ["trial_ranker"])
        self.assertEqual(row["summary"], {"reason":"plateau"})

    def test_worker_steps(self):
        backend = Mock(return_value=dict(text="{}", usage=[10,2]))
        budget = Budget(backend, worker_steps=1)
        spec = dict(task="read",context={},output_schema={})
        self.assertEqual(budget.call("single",spec), ({},None))
        self.assertEqual(budget.call("single",spec)[1], "worker_steps_budget")
        backend.assert_called_once()

    def test_escalate_no_calls(self):
        backend = Mock()
        self.assertEqual(run_query(DATA,"help",Budget(backend))["status"],"escalate")
        backend.assert_not_called()
