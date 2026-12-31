import json
import unittest
from AG02.exits import HERE, investigate, demo


class Exits(unittest.TestCase):
    def test_exits(self):
        rows = demo()
        self.assertEqual(rows, json.loads((HERE / "fixtures.json").read_bytes()))
        self.assertEqual([r["reason"] for r in rows.values()],
                         ["verified", "max_turns", "token_budget", "deadline",
                          "repeat", "oscillation", "refusal"])
        self.assertNotIn("handoff", rows["natural"])
        for key, row in rows.items():
            if key != "natural":
                self.assertEqual(row["status"], "awaiting_human")
                self.assertNotIn("result", row)
                self.assertTrue(row["handoff"]["owner"])
        self.assertEqual(rows["steps"]["handoff"]["missing"], ["trials"])
        self.assertEqual(rows["no_progress"]["turns"], 3)

    def test_timeout_during_call(self):
        def slow(*args):
            raise TimeoutError()
        result = investigate(slow)
        self.assertEqual(result["reason"], "deadline")
        self.assertEqual(result["turns"], 1)
        self.assertEqual(result["status"], "awaiting_human")

    def test_unknown(self):
        result = investigate(lambda *args: dict(done_reason="other", prompt_eval_count=1, eval_count=1))
        self.assertEqual(result["reason"], "unknown_stop")
        self.assertEqual(result["status"], "awaiting_human")
